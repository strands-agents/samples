use std::path::PathBuf;
use std::sync::Arc;

use strands::SearchOptions;
use strands::storage::LocalFileStorage;
use strands::vended_memory_stores::file_memory_store::{FileMemoryStore, FileMemoryStoreConfig};

#[tokio::main]
async fn main() -> strands::Result<()> {
    let root = std::env::var_os("MEMORY_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(".workshop-memory"));
    let store = FileMemoryStore::new(FileMemoryStoreConfig {
        description: Some("Durable customer support preferences".to_owned()),
        storage: Some(Arc::new(LocalFileStorage::new(&root))),
        ..FileMemoryStoreConfig::new("support")
    })?;

    let key = store
        .add(
            "# Riley preferences\nUse concise delivery updates and avoid SMS notifications.",
            None,
        )
        .await?;
    let matches = store
        .search(
            "How should Riley receive delivery updates?",
            SearchOptions::default(),
        )
        .await?;

    println!("stored {key} under {}", root.display());
    for entry in matches {
        println!("memory match:\n{}", entry.content);
    }
    Ok(())
}
