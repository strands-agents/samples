use std::time::Duration;

use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpStream;
use tokio::time::timeout;

use strands_rust_agent_application::production::{
    validate_agentcore_ping_response, validate_chat_response, validate_health_response,
    validate_readiness_response,
};

struct HttpResponse {
    status_line: String,
    body: String,
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let base_url = std::env::var("BASE_URL").unwrap_or_else(|_| "http://127.0.0.1:8000".to_owned());
    let authority = base_url
        .strip_prefix("http://")
        .ok_or("BASE_URL must use http:// for this dependency-free smoke test")?
        .trim_end_matches('/');
    let timeout_seconds = std::env::var("SMOKE_TIMEOUT_SECONDS")
        .ok()
        .and_then(|value| value.parse::<u64>().ok())
        .filter(|seconds| (1..=120).contains(seconds))
        .unwrap_or(30);
    let request_timeout = Duration::from_secs(timeout_seconds);

    let health = request(authority, "GET", "/health", None, &[], request_timeout).await?;
    validate_health_response(&health.status_line, &health.body)?;
    println!("passed: GET {base_url}/health");

    let readiness = request(authority, "GET", "/ready", None, &[], request_timeout).await?;
    validate_readiness_response(&readiness.status_line, &readiness.body)?;
    println!("passed: GET {base_url}/ready");

    let ping = request(authority, "GET", "/ping", None, &[], request_timeout).await?;
    validate_agentcore_ping_response(&ping.status_line, &ping.body)?;
    println!("passed: GET {base_url}/ping returned the AgentCore health contract");

    let chat_body = serde_json::json!({
        "chat": "release-smoke-check",
        "message": "Reply with one short sentence confirming that the support agent can answer."
    })
    .to_string();
    let chat = request(
        authority,
        "POST",
        "/api/chat",
        Some(&chat_body),
        &[],
        request_timeout,
    )
    .await?;
    validate_chat_response(&chat.status_line, &chat.body)?;
    println!("passed: POST {base_url}/api/chat returned the shared {{text, ui}} contract");

    let invocation_body = serde_json::json!({
        "prompt": "Reply with one short sentence confirming that the support agent can answer."
    })
    .to_string();
    let agentcore_headers = [(
        "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id",
        "agentcore-release-smoke-00000000000000000001",
    )];
    let invocation = request(
        authority,
        "POST",
        "/invocations",
        Some(&invocation_body),
        &agentcore_headers,
        request_timeout,
    )
    .await?;
    validate_chat_response(&invocation.status_line, &invocation.body)?;
    println!(
        "passed: POST {base_url}/invocations returned the AgentCore-compatible {{text, ui}} contract"
    );
    println!("Model-dependent wording was intentionally not asserted.");
    Ok(())
}

async fn request(
    authority: &str,
    method: &str,
    path: &str,
    body: Option<&str>,
    headers: &[(&str, &str)],
    request_timeout: Duration,
) -> Result<HttpResponse, Box<dyn std::error::Error>> {
    timeout(
        request_timeout,
        request_inner(authority, method, path, body, headers),
    )
    .await
    .map_err(|_| format!("{method} {path} exceeded {request_timeout:?}"))?
}

async fn request_inner(
    authority: &str,
    method: &str,
    path: &str,
    body: Option<&str>,
    headers: &[(&str, &str)],
) -> Result<HttpResponse, Box<dyn std::error::Error>> {
    let body = body.unwrap_or_default();
    let mut request = format!(
        "{method} {path} HTTP/1.1\r\nHost: {authority}\r\nConnection: close\r\nContent-Length: {}\r\n",
        body.len()
    );
    if !body.is_empty() {
        request.push_str("Content-Type: application/json\r\n");
    }
    for (name, value) in headers {
        request.push_str(name);
        request.push_str(": ");
        request.push_str(value);
        request.push_str("\r\n");
    }
    request.push_str("\r\n");
    request.push_str(body);

    let mut stream = TcpStream::connect(authority).await?;
    stream.write_all(request.as_bytes()).await?;
    let mut response = String::new();
    stream.read_to_string(&mut response).await?;

    let (headers, body) = response
        .split_once("\r\n\r\n")
        .ok_or("response did not contain an HTTP header boundary")?;
    let status_line = headers.lines().next().ok_or("response was empty")?;
    Ok(HttpResponse {
        status_line: status_line.to_owned(),
        body: body.to_owned(),
    })
}
