//! Shell execution tool.

use crate::traits::BaseTool;
use once_cell::sync::Lazy;
use openjarvis_core::{OpenJarvisError, ToolResult, ToolSpec};
use serde_json::Value;
use std::collections::HashMap;
use std::io::Read;
use std::process::{Command, Stdio};
use std::sync::mpsc::{self, Receiver};
use std::thread;
use std::time::{Duration, Instant};

static SPEC: Lazy<ToolSpec> = Lazy::new(|| ToolSpec {
    name: "shell_exec".into(),
    description: "Execute a shell command and return its output".into(),
    parameters: serde_json::json!({
        "type": "object",
        "properties": {
            "command": { "type": "string", "description": "Shell command to execute" },
            "cwd": { "type": "string", "description": "Working directory (optional)" }
        },
        "required": ["command"]
    }),
    category: "system".into(),
    cost_estimate: 0.0,
    latency_estimate: 0.0,
    requires_confirmation: true,
    timeout_seconds: 30.0,
    required_capabilities: vec!["code:execute".into()],
    metadata: HashMap::new(),
});

const MAX_OUTPUT_BYTES: usize = 102_400;

pub struct ShellExecTool;

fn shell_command(command: &str) -> Command {
    if cfg!(target_os = "windows") {
        let mut cmd = Command::new("cmd");
        cmd.args(["/C", command]);
        cmd
    } else {
        let mut cmd = Command::new("sh");
        cmd.args(["-c", command]);
        cmd
    }
}

fn result_with_metadata(
    success: bool,
    content: String,
    returncode: i64,
    timeout: u64,
    cwd: Option<&str>,
) -> ToolResult {
    let mut result = if success {
        ToolResult::success("shell_exec", content)
    } else {
        ToolResult::failure("shell_exec", content)
    };
    result
        .metadata
        .insert("returncode".into(), returncode.into());
    result
        .metadata
        .insert("timeout_used".into(), timeout.into());
    if let Some(directory) = cwd {
        result
            .metadata
            .insert("working_dir".into(), directory.into());
    }
    result
}

fn output_reader<R>(mut reader: R) -> Receiver<std::io::Result<Vec<u8>>>
where
    R: Read + Send + 'static,
{
    let (sender, receiver) = mpsc::channel();
    drop(thread::spawn(move || {
        let mut bytes = Vec::new();
        let result = reader.read_to_end(&mut bytes).map(|_| bytes);
        let _ = sender.send(result);
    }));
    receiver
}

fn receive_output(receiver: Receiver<std::io::Result<Vec<u8>>>) -> std::io::Result<Vec<u8>> {
    match receiver.recv_timeout(Duration::from_secs(1)) {
        Ok(result) => result,
        Err(error) => Err(std::io::Error::other(error)),
    }
}

fn truncate_output(bytes: &[u8], stream: &str) -> String {
    let truncated = bytes.len() > MAX_OUTPUT_BYTES;
    let end = bytes.len().min(MAX_OUTPUT_BYTES);
    let mut output = String::from_utf8_lossy(&bytes[..end]).into_owned();
    if truncated {
        output.push_str(&format!("\n... ({stream} truncated)"));
    }
    output
}

fn execute_secure(
    command: &str,
    cwd: Option<&str>,
    timeout: u64,
    env: Option<HashMap<String, String>>,
) -> ToolResult {
    let mut command = shell_command(command);
    if let Some(directory) = cwd {
        command.current_dir(directory);
    }
    if let Some(env) = env {
        command.env_clear();
        command.envs(env);
    }
    command.stdout(Stdio::piped()).stderr(Stdio::piped());

    let mut child = match command.spawn() {
        Ok(child) => child,
        Err(error) => {
            return result_with_metadata(
                false,
                format!("Failed to execute: {error}"),
                -1,
                timeout,
                cwd,
            );
        }
    };
    let stdout = match child.stdout.take() {
        Some(stdout) => stdout,
        None => {
            return result_with_metadata(
                false,
                "Failed to capture stdout".into(),
                -1,
                timeout,
                cwd,
            );
        }
    };
    let stderr = match child.stderr.take() {
        Some(stderr) => stderr,
        None => {
            return result_with_metadata(
                false,
                "Failed to capture stderr".into(),
                -1,
                timeout,
                cwd,
            );
        }
    };
    let stdout_receiver = output_reader(stdout);
    let stderr_receiver = output_reader(stderr);
    let deadline = Instant::now() + Duration::from_secs(timeout);

    let status = loop {
        match child.try_wait() {
            Ok(Some(status)) => break status,
            Ok(None) => {
                if Instant::now() >= deadline {
                    let _ = child.kill();
                    let _ = child.wait();
                    return result_with_metadata(
                        false,
                        format!("Command timed out after {timeout} seconds."),
                        -1,
                        timeout,
                        cwd,
                    );
                }
                thread::sleep(Duration::from_millis(10));
            }
            Err(error) => {
                let _ = child.kill();
                let _ = child.wait();
                return result_with_metadata(
                    false,
                    format!("Failed to wait for command: {error}"),
                    -1,
                    timeout,
                    cwd,
                );
            }
        }
    };

    let stdout = match receive_output(stdout_receiver) {
        Ok(bytes) => bytes,
        Err(error) => {
            return result_with_metadata(
                false,
                format!("Failed to read stdout: {error}"),
                i64::from(status.code().unwrap_or(-1)),
                timeout,
                cwd,
            );
        }
    };
    let stderr = match receive_output(stderr_receiver) {
        Ok(bytes) => bytes,
        Err(error) => {
            return result_with_metadata(
                false,
                format!("Failed to read stderr: {error}"),
                i64::from(status.code().unwrap_or(-1)),
                timeout,
                cwd,
            );
        }
    };
    let exit_code = status.code().unwrap_or(-1);
    let stdout = truncate_output(&stdout, "stdout");
    let stderr = truncate_output(&stderr, "stderr");
    let content =
        format!("Exit code: {exit_code}\n--- stdout ---\n{stdout}\n--- stderr ---\n{stderr}");
    result_with_metadata(
        status.success(),
        content,
        i64::from(exit_code),
        timeout,
        cwd,
    )
}

impl BaseTool for ShellExecTool {
    fn tool_id(&self) -> &str {
        "shell_exec"
    }

    fn spec(&self) -> &ToolSpec {
        &SPEC
    }

    fn execute(&self, params: &Value) -> Result<ToolResult, OpenJarvisError> {
        let command = params["command"].as_str().unwrap_or("");
        let cwd = params["cwd"].as_str();

        if params.get("timeout").is_some() || params.get("env").is_some() {
            let timeout = params["timeout"].as_u64().unwrap_or(30);
            let env = params["env"].as_object().map(|values| {
                values
                    .iter()
                    .filter_map(|(key, value)| {
                        value.as_str().map(|value| (key.clone(), value.to_string()))
                    })
                    .collect::<HashMap<_, _>>()
            });
            return Ok(execute_secure(command, cwd, timeout, env));
        }

        let mut command = shell_command(command);
        if let Some(directory) = cwd {
            command.current_dir(directory);
        }

        match command.output() {
            Ok(output) => {
                let stdout = String::from_utf8_lossy(&output.stdout);
                let stderr = String::from_utf8_lossy(&output.stderr);
                let exit_code = output.status.code().unwrap_or(-1);

                let content = format!(
                    "Exit code: {exit_code}\n--- stdout ---\n{stdout}\n--- stderr ---\n{stderr}"
                );

                if output.status.success() {
                    Ok(ToolResult::success("shell_exec", content))
                } else {
                    Ok(ToolResult::failure("shell_exec", content))
                }
            }
            Err(error) => Ok(ToolResult::failure(
                "shell_exec",
                format!("Failed to execute: {error}"),
            )),
        }
    }
}
