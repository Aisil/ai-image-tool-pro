document.addEventListener('DOMContentLoaded', () => {
  const fileInput = document.getElementById('csvFile');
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

  // ГЛОБАЛЬНАЯ ПЕРЕМЕННАЯ ДЛЯ КЭША
  // Это гарантирует, что если вы видите зеленую плашку, данные точно есть
  let globalCachedData = null;

  // === 1. ЗАГРУЗКА ПРИ ОТКРЫТИИ ===
  
  chrome.storage.local.get(['savedCsvData', 'savedFileName'], (result) => {
    if (result.savedCsvData && result.savedFileName) {
      console.log('Данные восстановлены из памяти');
      // Сохраняем в кэш
      globalCachedData = result.savedCsvData;
      // Показываем интерфейс
      showLoadedFileUI(result.savedFileName);
    } else {
      showEmptyUI();
    }
  });

  // Проверка статуса автозаполнения
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs[0]) {
      chrome.tabs.sendMessage(tabs[0].id, { action: "CHECK_STATUS" }, (response) => {
        if (chrome.runtime.lastError) return; // Игнорируем ошибки связи при старте
        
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
    if (file) processFile(file);
  });

  // Кнопка ЗАПОЛНИТЬ
  fillBtn.addEventListener('click', () => {
    // 1. Сначала пробуем взять из кэша (самый надежный способ)
    if (globalCachedData) {
      const fileName = fileNameSpan.textContent || 'memory.csv';
      sendActionToTab({ 
        action: "PARSE_CSV", 
        csvData: globalCachedData 
      }, `Данные из файла "${fileName}" отправлены`);
      return;
    }

    // 2. Если кэша нет, пробуем взять из инпута (если пользователь только что выбрал файл, но логика сбилась)
    const file = fileInput.files[0];
    if (file) {
      processFile(file); // Это и сохранит, и отправит
      return;
    }

    // 3. Если и файла нет, пробуем последний шанс - перечитать storage
    chrome.storage.local.get(['savedCsvData'], (result) => {
      if (result.savedCsvData) {
        globalCachedData = result.savedCsvData; // Обновляем кэш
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
    // Используем кэш или читаем память
    const dataToSend = globalCachedData;
    
    if (dataToSend) {
        runAutoFill(dataToSend);
    } else {
        chrome.storage.local.get(['savedCsvData'], (result) => {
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
    chrome.storage.local.remove(['savedCsvData', 'savedFileName'], () => {
      globalCachedData = null; // Очищаем кэш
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
  chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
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
    if (!file.name.endsWith('.csv')) {
      showError('Ошибка: Нужен файл .csv');
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      const csvData = e.target.result;
      
      // Сразу сохраняем в глобальную переменную (быстрый доступ)
      globalCachedData = csvData;

      // И сохраняем в память (для перезагрузки)
      chrome.storage.local.set({ 
        savedCsvData: csvData,
        savedFileName: file.name 
      }, () => {
        showLoadedFileUI(file.name);
        clearError();
        
        // Пробуем отправить сразу
        chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
           if(tabs[0]) {
               chrome.tabs.sendMessage(tabs[0].id, { 
                   action: "PARSE_CSV", 
                   csvData: csvData 
               }, () => {
                   if (chrome.runtime.lastError) {
                       console.log('Вкладка не готова, но файл сохранен');
                   } else {
                       setStatus(`Файл "${file.name}" готов к работе`);
                   }
               });
           }
        });
      });
    };
    reader.readAsText(file, 'utf-8');
  }

  function sendActionToTab(message, successMessage = null) {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs[0]) {
        showError('Нет активной вкладки');
        return;
      }
      
      chrome.tabs.sendMessage(tabs[0].id, message, (response) => {
        if (chrome.runtime.lastError) {
          showError('Ошибка: Обновите страницу WordPress (F5)');
          if (message.action === 'START_AUTOMATION') showAutoFillStoppedUI();
          return;
        }

        if (successMessage) setStatus(successMessage);
        
        if (response && response.success === false) {
           showError(response.message || 'Ошибка выполнения');
        } else if (response && response.found === false && message.action === 'PARSE_CSV') {
           // Если файл есть, но для текущей картинки ничего не нашли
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
    
    // Скрываем инпут, но оставляем его в DOM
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