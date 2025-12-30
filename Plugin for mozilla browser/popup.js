document.addEventListener('DOMContentLoaded', () => {
  console.log("Popup DOMContentLoaded");
  // Cross-browser API support
  const api = window.browser || window.chrome;

  const fileInput = document.getElementById('csvFile');
  if (!fileInput) {
    console.error("Critical: csvFile input not found!");
    return;
  }

  const errorDiv = document.getElementById('error');
  const fillBtn = document.getElementById('fillBtn');
  const clearBtn = document.getElementById('clearBtn');
  const reloadBtn = document.getElementById('reloadBtn');
  const removeBtn = document.getElementById('removeBtn');
  const currentFileDiv = document.getElementById('currentFile');
  const fileNameSpan = document.getElementById('fileName');
  const statusDiv = document.getElementById('status');
  const copyPromptBtn = document.getElementById('copyPrompt');
  const autoFillBtn = document.getElementById('autoFillBtn');
  const stopAutoFillBtn = document.getElementById('stopAutoFillBtn');
  const autoStatusDiv = document.getElementById('autoStatus');
  const currentImageSpan = document.getElementById('currentImage');
  const processedCountSpan = document.getElementById('processedCount');
  const delayInput = document.getElementById('delayInput');

  let globalCachedData = null;

  // --- LOGGING ---
  function log(msg) {
    console.log(msg);
    // Optional: Uncomment to debug in UI
    // setStatus(msg); 
  }

  const openTabLink = document.getElementById('openInTab');
  if (openTabLink) {
    openTabLink.addEventListener('click', (e) => {
      e.preventDefault();
      api.tabs.create({ url: api.runtime.getURL('popup.html') });
      window.close(); // Close the popup
    });
  }

  // === 1. ЗАГРУЗКА ПРИ ОТКРЫТИИ ===
  api.storage.local.get(['savedCsvData', 'savedFileName'], (result) => {
    // Firefox might return a promise if not using callback? 
    // Actually window.browser returns promise, window.chrome uses callback.
    // If we use 'api' which might be 'browser', we should handle checks.
    // But 'browser.storage.local.get' usually supports callback too or returns promise.
    // For safety in this specific script, let's stick to 'chrome' style if 'browser' isn't forced, 
    // OR just handle the object safely.

    // In Firefox 'browser' namespace, get returns a Promise. 
    // 'chrome' namespace returns nothing and uses callback.
    // We will stick to 'chrome' namespace if available for callback consistency, usually it works in FF.
    // But let's handle the data check robustly.

    if (chrome.runtime.lastError) {
      showError("Storage Error: " + chrome.runtime.lastError.message);
      return;
    }

    if (result && result.savedCsvData && result.savedFileName) {
      log('Данные восстановлены из памяти');
      globalCachedData = result.savedCsvData;
      showLoadedFileUI(result.savedFileName);
    } else {
      showEmptyUI();
    }
  });

  // Проверка статуса автозаполнения
  api.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs[0]) {
      api.tabs.sendMessage(tabs[0].id, { action: "CHECK_STATUS" }, (response) => {
        if (api.runtime.lastError) return;

        if (response && response.isAutomating) {
          showAutoFillRunningUI();
          if (response.processed) {
            processedCountSpan.textContent = `Обработано: ${response.processed}`;
          }
        }
      });
    }
  });

  // === 2. ОБРАБОТЧИКИ КНОПОК ===

  // Выбор файла через обзор
  fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
      processFile(file);
    }
  });

  // Кнопка ЗАПОЛНИТЬ
  fillBtn.addEventListener('click', () => {
    if (globalCachedData) {
      const fileName = fileNameSpan.textContent || 'memory.csv';
      sendActionToTab({
        action: "PARSE_CSV",
        csvData: globalCachedData
      }, `Данные из файла "${fileName}" отправлены`);
      return;
    }

    const file = fileInput.files[0];
    if (file) {
      processFile(file);
      return;
    }

    api.storage.local.get(['savedCsvData'], (result) => {
      if (result.savedCsvData) {
        globalCachedData = result.savedCsvData;
        sendActionToTab({
          action: "PARSE_CSV",
          csvData: result.savedCsvData
        }, 'Данные отправлены');
      } else {
        showError('Файл не загружен! Пожалуйста, выберите файл заново.');
      }
    });
  });

  // Кнопка АВТОЗАПОЛНЕНИЕ
  autoFillBtn.addEventListener('click', () => {
    const dataToSend = globalCachedData;
    if (dataToSend) {
      runAutoFill(dataToSend);
    } else {
      api.storage.local.get(['savedCsvData'], (result) => {
        if (result.savedCsvData) {
          globalCachedData = result.savedCsvData;
          runAutoFill(result.savedCsvData);
        } else {
          showError('Ошибка: Данные файла потеряны. Загрузите файл снова.');
        }
      });
    }
  });

  function runAutoFill(csvData) {
    showAutoFillRunningUI();
    sendActionToTab({
      action: "START_AUTOMATION",
      csvData: csvData,
      delay: parseInt(delayInput.value) * 1000
    }, 'Автозаполнение запущено');
  }

  stopAutoFillBtn.addEventListener('click', () => {
    showAutoFillStoppedUI();
    sendActionToTab({ action: "STOP_AUTO_FILL" }, 'Остановлено');
  });

  clearBtn.addEventListener('click', () => {
    sendActionToTab({ action: "CLEAR_FIELDS" }, 'Поля очищены');
  });

  reloadBtn.addEventListener('click', () => fileInput.click());

  removeBtn.addEventListener('click', () => {
    api.storage.local.remove(['savedCsvData', 'savedFileName'], () => {
      globalCachedData = null;
      showEmptyUI();
      setStatus('Файл удален из памяти');
    });
  });

  copyPromptBtn.addEventListener('click', () => {
    const promptText = document.querySelector('.prompt-text').value;
    navigator.clipboard.writeText(promptText).then(() => {
      const originalText = copyPromptBtn.textContent;
      copyPromptBtn.textContent = 'Скопировано!';
      setTimeout(() => copyPromptBtn.textContent = originalText, 2000);
    });
  });

  // Сообщения от контента
  api.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "AUTO_FILL_UPDATE") {
      currentImageSpan.textContent = `Изображение: ${request.imageName}`;
      processedCountSpan.textContent = `Обработано: ${request.processed}`;
    } else if (request.action === "AUTO_FILL_FINISHED") {
      showAutoFillStoppedUI();
      setStatus(`Готово. Обработано: ${request.processed}`);
    }
  });

  // === ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===

  function processFile(file) {
    setStatus("Чтение файла...");

    // Validating extension loosely to prevent issues
    if (!file.name.toLowerCase().endsWith('.csv')) {
      showError('Ошибка: Выберите файл с расширением .csv');
      return;
    }

    const reader = new FileReader();

    reader.onload = (e) => {
      const csvData = e.target.result;
      log("File read success, length: " + csvData.length);

      globalCachedData = csvData;

      api.storage.local.set({
        savedCsvData: csvData,
        savedFileName: file.name
      }, () => {
        if (api.runtime.lastError) {
          showError("Storage Error: " + api.runtime.lastError.message);
          return;
        }

        showLoadedFileUI(file.name);
        clearError();

        api.tabs.query({ active: true, currentWindow: true }, (tabs) => {
          if (tabs[0]) {
            api.tabs.sendMessage(tabs[0].id, {
              action: "PARSE_CSV",
              csvData: csvData
            }, (resp) => {
              if (api.runtime.lastError) {
                log('Вкладка не готова, но файл сохранен');
              } else {
                setStatus(`Файл "${file.name}" готов к работе`);
              }
            });
          }
        });
      });
    };

    reader.onerror = (e) => {
      showError("Ошибка чтения файла: " + e.target.error);
    };

    try {
      reader.readAsText(file, 'utf-8');
    } catch (err) {
      showError("Ошибка запуска чтения: " + err.message);
    }
  }

  function sendActionToTab(message, successMessage = null) {
    api.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs[0]) {
        showError('Нет активной вкладки');
        return;
      }

      api.tabs.sendMessage(tabs[0].id, message, (response) => {
        if (api.runtime.lastError) {
          showError('Ошибка: Обновите страницу WordPress (F5)');
          if (message.action === 'START_AUTOMATION') showAutoFillStoppedUI();
          return;
        }

        if (successMessage) setStatus(successMessage);

        if (response && response.success === false) {
          showError(response.message || 'Ошибка выполнения');
        } else if (response && response.found === false && message.action === 'PARSE_CSV') {
          setStatus('Файл отправлен, но для текущего фото нет данных в CSV');
        }
      });
    });
  }

  function showLoadedFileUI(fileName) {
    fileNameSpan.textContent = fileName;
    currentFileDiv.style.display = 'block';
    currentFileDiv.classList.add('loaded');

    reloadBtn.style.display = 'inline-block';
    removeBtn.style.display = 'inline-block';
    autoFillBtn.style.display = 'inline-block';
    fillBtn.textContent = 'Заполнить из памяти';

    fileInput.value = '';
  }

  function showEmptyUI() {
    currentFileDiv.style.display = 'none';
    currentFileDiv.classList.remove('loaded');
    fileNameSpan.textContent = '';
    globalCachedData = null;

    reloadBtn.style.display = 'none';
    removeBtn.style.display = 'none';

    showAutoFillStoppedUI();
    autoFillBtn.style.display = 'none';

    fillBtn.textContent = 'Заполнить';
    fileInput.value = '';
  }

  function showAutoFillRunningUI() {
    autoFillBtn.style.display = 'none';
    stopAutoFillBtn.style.display = 'inline-block';
    autoStatusDiv.style.display = 'block';
  }

  function showAutoFillStoppedUI() {
    autoFillBtn.style.display = 'inline-block';
    stopAutoFillBtn.style.display = 'none';
    autoStatusDiv.style.display = 'none';
  }

  function showError(msg) {
    errorDiv.textContent = msg;
    errorDiv.style.display = 'block';
    setTimeout(() => {
      errorDiv.style.display = 'none';
      errorDiv.textContent = '';
    }, 5000);
  }

  function clearError() {
    errorDiv.style.display = 'none';
    errorDiv.textContent = '';
  }

  function setStatus(msg) {
    statusDiv.textContent = msg;
    setTimeout(() => { statusDiv.textContent = ''; }, 3000);
  }
});