const fileInput = document.getElementById("audio-file");
const transcribeButton = document.getElementById("transcribe-button");
const statusText = document.getElementById("status-text");
const selectedFile = document.getElementById("selected-file");
const errorText = document.getElementById("error-text");
const downloadLink = document.getElementById("download-link");
const filePickerText = document.getElementById("file-picker-text");

let pollingTimer = null;

function setStatus(text, stateClass) {
  statusText.textContent = text;
  statusText.className = `status ${stateClass}`;
}

function showError(message) {
  errorText.textContent = message;
  errorText.classList.remove("hidden");
}

function clearError() {
  errorText.textContent = "";
  errorText.classList.add("hidden");
}

function resetResultState() {
  downloadLink.classList.add("hidden");
  downloadLink.removeAttribute("href");
}

function stopPolling() {
  if (pollingTimer) {
    window.clearTimeout(pollingTimer);
    pollingTimer = null;
  }
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  let payload = {};

  try {
    payload = await response.json();
  } catch {
    payload = {};
  }

  if (!response.ok) {
    throw new Error(payload.detail || "Произошла ошибка при обращении к серверу.");
  }

  return payload;
}

async function pollStatus(jobId) {
  try {
    const payload = await fetchJson(`/status/${jobId}`);

    if (payload.status === "processing") {
      setStatus("Обработка", "status-processing");
      pollingTimer = window.setTimeout(() => pollStatus(jobId), 2000);
      return;
    }

    if (payload.status === "completed") {
      setStatus("Готово", "status-completed");
      if (payload.download_url) {
        downloadLink.href = payload.download_url;
        downloadLink.classList.remove("hidden");
      }
      transcribeButton.disabled = false;
      return;
    }

    if (payload.status === "failed") {
      setStatus("Ошибка", "status-error");
      showError(payload.error || "Не удалось завершить обработку файла.");
      transcribeButton.disabled = false;
      return;
    }

    setStatus("Файл загружен", "status-uploaded");
    pollingTimer = window.setTimeout(() => pollStatus(jobId), 2000);
  } catch (error) {
    setStatus("Ошибка", "status-error");
    showError(error.message);
    transcribeButton.disabled = false;
  }
}

fileInput.addEventListener("change", () => {
  stopPolling();
  clearError();
  resetResultState();

  const [file] = fileInput.files;
  if (!file) {
    selectedFile.textContent = "Файл не выбран, выберите его для запуска транскрибации";
    filePickerText.textContent = "Файл не выбран, выберите его для обработки";
    transcribeButton.disabled = true;
    setStatus("Файл еще не выбран", "status-idle");
    return;
  }

  selectedFile.textContent = `Выбран файл: ${file.name}`;
  filePickerText.textContent = file.name;
  transcribeButton.disabled = false;
  setStatus("Файл выбран", "status-selected");
});

transcribeButton.addEventListener("click", async () => {
  const [file] = fileInput.files;
  if (!file) {
    return;
  }

  stopPolling();
  clearError();
  resetResultState();
  transcribeButton.disabled = true;
  setStatus("Загрузка", "status-uploading");

  try {
    const formData = new FormData();
    formData.append("file", file);

    const uploadPayload = await fetchJson("/upload", {
      method: "POST",
      body: formData,
    });

    const currentJobId = uploadPayload.job_id;

    setStatus("Файл загружен", "status-uploaded");

    await fetchJson(`/transcribe/${currentJobId}`, {
      method: "POST",
    });

    setStatus("Обработка", "status-processing");
    await pollStatus(currentJobId);
  } catch (error) {
    setStatus("Ошибка", "status-error");
    showError(error.message);
    transcribeButton.disabled = false;
  }
});
