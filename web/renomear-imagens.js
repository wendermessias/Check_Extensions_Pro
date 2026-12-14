(() => {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const fileInput = byId("image-files");
  const chooseButton = byId("choose-files");
  const clearButton = byId("clear-files");
  const baseInput = byId("base-name");
  const passwordInput = byId("zip-password");
  const createButton = byId("create-zip");
  const previewRows = byId("preview-rows");
  const supportedExtensions = new Set(["png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff", "gif"]);
  let selectedFiles = [];

  function safeBaseName(value) {
    return String(value || "")
      .replace(/[\\/:*?"<>|\x00-\x1f]/g, "_")
      .trim()
      .replace(/[. ]+$/, "") || "imagem";
  }

  function fileExtension(name) {
    const dot = name.lastIndexOf(".");
    return dot > 0 ? name.slice(dot) : "";
  }

  function newNameFor(file, index) {
    const sequence = String(index + 1).padStart(3, "0");
    return `${safeBaseName(baseInput.value)} ${sequence}${fileExtension(file.name)}`;
  }

  function setStatus(message, isError = false) {
    const status = byId("status-message");
    status.textContent = message;
    status.classList.toggle("error", isError);
  }

  function updatePreview() {
    previewRows.replaceChildren();
    const count = selectedFiles.length;
    byId("selection-count").textContent = count === 0
      ? "Nenhuma imagem selecionada"
      : `${count} ${count === 1 ? "imagem selecionada" : "imagens selecionadas"}`;
    byId("preview-summary").textContent = count === 0
      ? "Selecione imagens para ver a prévia"
      : `${count} arquivo(s) na sequência`;
    clearButton.disabled = count === 0;

    if (!count) {
      const row = document.createElement("tr");
      row.className = "empty-row";
      const cell = document.createElement("td");
      cell.colSpan = 2;
      cell.textContent = "Os nomes dos arquivos aparecerão aqui.";
      row.append(cell);
      previewRows.append(row);
    } else {
      selectedFiles.forEach((file, index) => {
        const row = document.createElement("tr");
        const oldName = document.createElement("td");
        const newName = document.createElement("td");
        oldName.textContent = file.name;
        newName.textContent = newNameFor(file, index);
        row.append(oldName, newName);
        previewRows.append(row);
      });
    }

    createButton.disabled = count === 0 || !passwordInput.value;
  }

  function acceptFiles(files) {
    const incoming = Array.from(files);
    const invalid = incoming.filter((file) => {
      const extension = fileExtension(file.name).slice(1).toLowerCase();
      return !supportedExtensions.has(extension);
    });
    selectedFiles = incoming.filter((file) => {
      const extension = fileExtension(file.name).slice(1).toLowerCase();
      return supportedExtensions.has(extension);
    });
    if (invalid.length) {
      setStatus(`${invalid.length} arquivo(s) ignorado(s): formato não suportado.`, true);
    } else {
      setStatus("");
    }
    updatePreview();
  }

  async function createEncryptedZip() {
    const password = passwordInput.value;
    if (!selectedFiles.length || !password) return;
    if (!window.crypto || typeof window.crypto.getRandomValues !== "function") {
      setStatus("Este navegador não oferece geração segura de números aleatórios. Use um navegador atualizado.", true);
      return;
    }
    if (!window.zip || !window.zip.ZipWriter) {
      setStatus("Não foi possível carregar a biblioteca local de ZIP. Recarregue a página e tente novamente.", true);
      return;
    }

    createButton.disabled = true;
    chooseButton.disabled = true;
    clearButton.disabled = true;
    setStatus("Criptografando arquivos no navegador…");

    let writer;
    try {
      writer = new window.zip.ZipWriter(
        new window.zip.BlobWriter("application/zip"),
        {
          password,
          encryptionStrength: 3,
          useWebWorkers: false,
          compressionMethod: 0,
        },
      );

      for (let index = 0; index < selectedFiles.length; index += 1) {
        const file = selectedFiles[index];
        setStatus(`Criptografando ${index + 1} de ${selectedFiles.length}: ${file.name}`);
        await writer.add(newNameFor(file, index), new window.zip.BlobReader(file), {
          password,
          encryptionStrength: 3,
          compressionMethod: 0,
        });
      }

      const blob = await writer.close();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download = `${safeBaseName(baseInput.value)}_renomeadas.zip`;
      link.hidden = true;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
      setStatus("ZIP AES-256 criado no navegador. As imagens não foram enviadas ao Streamlit.");
    } catch (error) {
      if (writer) {
        try { await writer.close(); } catch (_closeError) { /* ZIP incompleto, descartado. */ }
      }
      setStatus(`Não foi possível criar o ZIP: ${error.message || error}`, true);
    } finally {
      chooseButton.disabled = false;
      clearButton.disabled = selectedFiles.length === 0;
      createButton.disabled = selectedFiles.length === 0 || !passwordInput.value;
    }
  }

  chooseButton.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => acceptFiles(fileInput.files));
  clearButton.addEventListener("click", () => {
    selectedFiles = [];
    fileInput.value = "";
    setStatus("");
    updatePreview();
  });
  baseInput.addEventListener("input", updatePreview);
  passwordInput.addEventListener("input", updatePreview);
  createButton.addEventListener("click", createEncryptedZip);
  updatePreview();
})();
