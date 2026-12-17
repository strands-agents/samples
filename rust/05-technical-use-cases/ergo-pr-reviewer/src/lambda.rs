mod hosted;

#[tokio::main]
async fn main() -> Result<(), lambda_runtime::Error> {
    hosted::run().await
}
