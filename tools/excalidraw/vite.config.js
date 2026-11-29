import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readdir, readFile, writeFile, stat } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

// Les diagrammes vivent dans le dépôt, pas dans l'outil.
const USE_CASES = fileURLToPath(new URL("../../docs/use-cases", import.meta.url));
const DIAGRAMS = path.join(USE_CASES, "excalidraw");
const IMAGES = path.join(USE_CASES, "images");
const VALID_NAME = /^[a-z0-9-]+$/;

const readBody = (req) =>
  new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });

const send = (res, status, body, type = "application/json") => {
  res.statusCode = status;
  res.setHeader("Content-Type", type);
  res.end(typeof body === "string" || Buffer.isBuffer(body) ? body : JSON.stringify(body));
};

// Mini API locale :
//   GET  /api/diagrams          liste des .excalidraw
//   GET  /api/diagrams/<nom>    contenu d'un diagramme
//   PUT  /api/diagrams/<nom>    enregistre le .excalidraw
//   PUT  /api/images/<nom>      enregistre l'export PNG
function diagramsApi() {
  return {
    name: "studynova-diagrams-api",
    configureServer(server) {
      server.middlewares.use("/api", async (req, res) => {
        try {
          const [kind, name] = req.url.split("?")[0].split("/").filter(Boolean);

          if (kind === "diagrams" && !name && req.method === "GET") {
            const files = (await readdir(DIAGRAMS)).filter((f) => f.endsWith(".excalidraw")).sort();
            return send(res, 200, files.map((f) => f.replace(/\.excalidraw$/, "")));
          }

          if (!name || !VALID_NAME.test(name)) return send(res, 400, { error: "nom invalide" });

          if (kind === "diagrams" && req.method === "GET") {
            return send(res, 200, await readFile(path.join(DIAGRAMS, `${name}.excalidraw`)));
          }
          if (kind === "diagrams" && req.method === "PUT") {
            const body = await readBody(req);
            JSON.parse(body.toString("utf8")); // refuse un contenu qui n'est pas du JSON
            await writeFile(path.join(DIAGRAMS, `${name}.excalidraw`), body);
            return send(res, 200, { ok: true });
          }
          if (kind === "images" && req.method === "PUT") {
            await writeFile(path.join(IMAGES, `${name}.png`), await readBody(req));
            return send(res, 200, { ok: true });
          }
          return send(res, 404, { error: "route inconnue" });
        } catch (err) {
          return send(res, 500, { error: String(err.message || err) });
        }
      });
    },
  };
}

// Vérifie au démarrage que les dossiers existent, pour un message clair.
await stat(DIAGRAMS);
await stat(IMAGES);

export default defineConfig({
  plugins: [react(), diagramsApi()],
  server: { host: "127.0.0.1", port: 5180, strictPort: true },
});
