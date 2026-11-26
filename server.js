// Servidor Express: entrega la aplicación web y una ruta simple de estado.
const express = require("express");
const path = require("path");

const app = express();
const PORT = process.env.PORT || 3000;
const publicDirectory = path.join(__dirname, "public");

app.use(express.json());
app.use(express.static(publicDirectory));

app.get("/api/health", (request, response) => {
  response.json({
    status: "ok",
    application: "Kotoduo",
    mode: "demo-localStorage"
  });
});

app.get("*", (request, response) => {
  response.sendFile(path.join(publicDirectory, "index.html"));
});

app.listen(PORT, () => {
  console.log(`Kotoduo disponible en http://localhost:${PORT}`);
});
