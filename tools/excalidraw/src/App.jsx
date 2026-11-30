import { useCallback, useEffect, useState } from "react";
import { Excalidraw, exportToBlob, serializeAsJSON } from "@excalidraw/excalidraw";
import "@excalidraw/excalidraw/index.css";

const put = (url, body, type) =>
  fetch(url, { method: "PUT", headers: { "Content-Type": type }, body }).then((r) => {
    if (!r.ok) throw new Error(`${r.status} sur ${url}`);
  });

const EMPTY_SCENE = { type: "excalidraw", version: 2, source: "studynova", elements: [], appState: {}, files: {} };

export default function App() {
  const [diagrams, setDiagrams] = useState([]);
  const [current, setCurrent] = useState(null); // { name, data }
  const [api, setApi] = useState(null);
  const [status, setStatus] = useState("");

  const refresh = () => fetch("/api/diagrams").then((r) => r.json()).then(setDiagrams);
  useEffect(() => {
    refresh();
  }, []);

  const open = async (name) => {
    const data = await fetch(`/api/diagrams/${name}`).then((r) => r.json());
    // `loadedAt` force le rechargement de l'éditeur, même si on rouvre le diagramme affiché.
    setCurrent({ name, data, loadedAt: Date.now() });
    setStatus("");
  };

  // Enregistre la scène (.excalidraw) et régénère le PNG (images/<nom>.png).
  const save = useCallback(async () => {
    if (!api || !current) return;
    const elements = api.getSceneElements();
    const appState = api.getAppState();
    const files = api.getFiles();
    try {
      await put(`/api/diagrams/${current.name}`, serializeAsJSON(elements, appState, files, "local"), "application/json");
      const png = await exportToBlob({
        elements,
        files,
        mimeType: "image/png",
        exportPadding: 24,
        appState: { ...appState, exportBackground: true, exportWithDarkMode: false, exportScale: 2 },
      });
      await put(`/api/images/${current.name}`, png, "image/png");
      setStatus(`Enregistré à ${new Date().toLocaleTimeString("fr-FR")} (.excalidraw + .png)`);
    } catch (err) {
      setStatus(`Erreur : ${err.message}`);
    }
  }, [api, current]);

  // Cmd/Ctrl + S enregistre dans le dépôt (capturé avant Excalidraw).
  useEffect(() => {
    const onKey = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        e.stopPropagation();
        save();
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [save]);

  const create = async () => {
    const name = window.prompt("Nom du diagramme (minuscules, chiffres, tirets) :", "uc09-nouveau");
    if (!name) return;
    if (!/^[a-z0-9-]+$/.test(name)) return setStatus("Nom invalide");
    if (diagrams.includes(name)) return setStatus("Ce diagramme existe déjà");
    await put(`/api/diagrams/${name}`, JSON.stringify(EMPTY_SCENE, null, 2), "application/json");
    await refresh();
    open(name);
  };

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>Diagrammes</h1>
        <ul>
          {diagrams.map((name) => (
            <li key={name}>
              <button className={current?.name === name ? "active" : ""} onClick={() => open(name)}>
                {name}
              </button>
            </li>
          ))}
        </ul>
        <button className="secondary" onClick={create}>
          + Nouveau diagramme
        </button>
        <div className="actions">
          <button onClick={save} disabled={!current}>
            Enregistrer (⌘S)
          </button>
          <p className="status">{status}</p>
          <p className="hint">Fichiers : docs/diagrammes/excalidraw/ et docs/diagrammes/images/</p>
        </div>
      </aside>
      <main className="editor">
        {current ? (
          <Excalidraw
            key={`${current.name}-${current.loadedAt}`}
            excalidrawAPI={setApi}
            langCode="fr-FR"
            initialData={{ ...current.data, scrollToContent: true }}
            UIOptions={{ canvasActions: { loadScene: false, saveToActiveFile: false } }}
          />
        ) : (
          <p className="empty">Choisis un diagramme à gauche.</p>
        )}
      </main>
    </div>
  );
}
