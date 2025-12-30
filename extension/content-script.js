let isAutomating = false;
let csvRows = [];
let processedImages = new Set();
let automationObserver = null;
let lastProcessedImageName = null;
let automationDelay = 1500;

chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  // 1. ПРОВЕРКА СТАТУСА (используется при открытии попапа)
  if (request.action === 'CHECK_STATUS') {
    sendResponse({ 
      isAutomating: isAutomating,
      processed: processedImages.size
    });
    return true;
  }

  // 2. ПАРСИНГ И ЗАПОЛНЕНИЕ (Одиночное)
  if (request.action === 'PARSE_CSV') {
    if (!request.csvData) {
        sendResponse({ success: false, message: 'Нет данных' });
        return true;
    }
    const rows = parseCSV(request.csvData);
    const found = fillFieldsForCurrentImage(rows);
    sendResponse({ success: true, found: found });
    return true;

  } else if (request.action === 'CLEAR_FIELDS') {
    clearAllFields();
    sendResponse({ success: true });
    return true;

  // 3. АВТОМАТИЗАЦИЯ
  } else if (request.action === 'START_AUTOMATION') {
    if (isAutomating) {
      sendResponse({ success: false, message: 'Уже запущено' });
      return true;
    }
    
    if (!request.csvData) {
        sendResponse({ success: false, message: 'Нет CSV данных' });
        return true;
    }

    if (request.delay) automationDelay = request.delay;

    csvRows = parseCSV(request.csvData);
    if (csvRows.length === 0) {
      sendResponse({ success: false, message: 'CSV пустой или некорректный' });
      return true;
    }

    isAutomating = true;
    processedImages.clear();
    lastProcessedImageName = null;
    startAutomation();
    sendResponse({ success: true }); 
    return true;

  } else if (request.action === 'STOP_AUTO_FILL') {
    stopAutomation('Остановлено пользователем');
    sendResponse({ success: true });
    return true;
  }
  
  // Возвращаем true для асинхронности (на всякий случай)
  return true;
});

// --- Функции управления ---

function startAutomation() {
  injectStopButton(); 

  const targetNode = document.querySelector('.media-modal') || document.body;
  
  // Следим за изменениями DOM (смена картинки)
  const observerCallback = (mutationsList) => {
    if (!isAutomating) return;
    
    // Проверяем, есть ли картинка
    const imageElement = document.querySelector('.attachment-details .details-image');
    if (imageElement) {
      const currentImage = getCurrentImageName();
      // Если имя картинки изменилось по сравнению с предыдущей обработанной
      if (currentImage && currentImage !== lastProcessedImageName) {
        lastProcessedImageName = currentImage; 
        // Небольшая задержка перед заполнением, чтобы поля успели подгрузиться
        setTimeout(processCurrentImage, 300);
      }
    }
  };
  
  automationObserver = new MutationObserver(observerCallback);
  automationObserver.observe(targetNode, { childList: true, subtree: true });

  // Запускаем для текущей (первой) картинки
  const initialImage = getCurrentImageName();
  if (initialImage) {
    lastProcessedImageName = initialImage;
    processCurrentImage();
  }
}

function processCurrentImage() {
  if (!isAutomating) return;

  const currentImage = getCurrentImageName();
  if (!currentImage) return;

  // Защита от зацикливания
  if (processedImages.has(currentImage)) {
    stopAutomation('Цикл обнаружен: это изображение уже было обработано.');
    chrome.runtime.sendMessage({ action: "AUTO_FILL_FINISHED", processed: processedImages.size });
    return;
  }

  console.log(`Обработка: ${currentImage}`);
  const filled = fillFieldsForImage(currentImage, csvRows);
  
  if (filled) {
      processedImages.add(currentImage);
      chrome.runtime.sendMessage({ 
          action: "AUTO_FILL_UPDATE", 
          imageName: currentImage,
          processed: processedImages.size 
      });
  }

  // Клик "Далее"
  setTimeout(() => {
    if (!isAutomating) return;
    const nextButton = document.querySelector('button.right, button.media-button.next');
    if (nextButton && !nextButton.disabled && nextButton.offsetParent !== null) {
      nextButton.click();
    } else {
      stopAutomation("Кнопка 'Далее' недоступна - конец списка.");
      chrome.runtime.sendMessage({ action: "AUTO_FILL_FINISHED", processed: processedImages.size });
    }
  }, automationDelay); 
}

function stopAutomation(reason) {
  if (!isAutomating) return;
  console.log(`Автоматизация стоп: ${reason}`);
  isAutomating = false;
  if (automationObserver) {
    automationObserver.disconnect();
    automationObserver = null;
  }
  removeStopButton();
}

// --- UI на странице ---

function injectStopButton() {
  removeStopButton(); 
  const stopButton = document.createElement('button');
  stopButton.id = 'automation-stop-button';
  stopButton.textContent = 'Остановить';
  Object.assign(stopButton.style, {
    position: 'fixed',
    top: '10px',
    right: '10px',
    zIndex: '999999',
    backgroundColor: '#dc3545',
    color: 'white',
    border: 'none',
    padding: '8px 15px',
    borderRadius: '4px',
    cursor: 'pointer',
    fontWeight: 'bold',
    fontSize: '13px'
  });
  stopButton.onclick = () => {
      stopAutomation('Нажата кнопка на странице');
      chrome.runtime.sendMessage({ action: "AUTO_FILL_FINISHED", processed: processedImages.size });
  };
  document.body.appendChild(stopButton);
}

function removeStopButton() {
  document.getElementById('automation-stop-button')?.remove();
}

// --- Парсинг и DOM ---

const parseCSV = (csv) => {
  const rows = [];
  // Разбиваем на строки, удаляем пустые
  const lines = csv.split(/\r?\n/).filter(line => line.trim() !== '');
  if (lines.length < 2) return [];
  const dataLines = lines.slice(1); // Пропускаем заголовок
  
  // Регулярка для CSV (поддерживает запятые внутри кавычек)
  // ВАЖНО: Определяем разделитель. Обычно это запятая для EN или точка с запятой для RU Excel.
  // Попробуем определить автоматически по первой строке данных.
  const firstLine = dataLines[0];
  const separator = firstLine.includes(';') ? ';' : ',';
  
  // Regex подстраивается под разделитель
  const regex = new RegExp(`(?:^|${separator})(?:"([^"]*(?:""[^"]*)*)"|([^"${separator}]*))`, 'g');

  for (const line of dataLines) {
    const fields = [];
    let match;
    while ((match = regex.exec(line))) {
      // match[1] - в кавычках, match[2] - без кавычек
      let val = match[1] !== undefined ? match[1] : match[2];
      // Убираем двойные кавычки ("") -> (")
      val = val ? val.replace(/""/g, '"').trim() : '';
      fields.push(val);
    }
    // Иногда regex добавляет лишнее пустое поле в конце, если строка заканчивается разделителем, это нормально
    if (fields.length > 0) rows.push(fields); 
  }
  return rows;
};

function getCurrentImageName() {
  const imageElement = document.querySelector('.attachment-details .details-image');
  if (!imageElement) return null;
  // src может быть полным URL. Берем только имя файла.
  // Убираем query parameters (?ver=...)
  const srcParts = imageElement.src.split('/');
  const fileName = srcParts[srcParts.length - 1].split('?')[0];
  return decodeURIComponent(fileName).toLowerCase();
}

function fillFieldsForCurrentImage(rows) {
  const currentImage = getCurrentImageName();
  if (currentImage) {
    return fillFieldsForImage(currentImage, rows);
  }
  return false;
}

function fillFieldsForImage(imageName, rows) {
  // Ищем строку. Индекс 0 - имя файла.
  const matchedRow = rows.find(row => row[0].toLowerCase() === imageName);

  if (matchedRow) {
    const inputs = getFieldInputs();
    
    // Порядок полей из промпта: FileName, Title, Description, Alt
    // matchedRow[0] = FileName
    const title = matchedRow[1] || '';
    const desc = matchedRow[2] || '';
    const alt = matchedRow[3] || '';

    const updateInput = (input, value) => {
        if (input) {
            input.value = value;
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
            input.dispatchEvent(new Event('blur', { bubbles: true }));
        }
    };

    if (inputs.title) updateInput(inputs.title, title);
    if (inputs.alt) updateInput(inputs.alt, alt);
    if (inputs.desc) updateInput(inputs.desc, desc);
    
    return true;
  }
  return false;
}

function clearAllFields() {
  const inputs = getFieldInputs();
  const clear = (inp) => { 
    if(inp) { 
        inp.value = ''; 
        inp.dispatchEvent(new Event('change', { bubbles: true })); 
    }
  };
  clear(inputs.title);
  clear(inputs.alt);
  clear(inputs.desc);
}

function getFieldInputs() {
  return {
    title: document.querySelector('#attachment-details-two-column-title') || document.querySelector('input[data-setting="title"]'),
    alt: document.querySelector('#attachment-details-two-column-alt-text') || document.querySelector('input[data-setting="alt"]'),
    desc: document.querySelector('#attachment-details-two-column-description') || document.querySelector('textarea[data-setting="description"]')
  };
}