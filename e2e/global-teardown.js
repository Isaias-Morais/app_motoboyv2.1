const fs = require("node:fs");

module.exports = async () => {
  const dbPath = process.env.E2E_DB_PATH;
  if (!dbPath) {
    return;
  }

  for (const sufixo of ["", "-journal", "-wal", "-shm"]) {
    try {
      fs.rmSync(`${dbPath}${sufixo}`, { force: true });
    } catch {
      // Ignora arquivo ainda bloqueado durante encerramento do servidor no Windows.
    }
  }
};
