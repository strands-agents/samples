process.env.PERSIST_SESSIONS = "1";
console.log("Restart this process, then continue the same browser chat.");
await import("./server.js");

export {};
