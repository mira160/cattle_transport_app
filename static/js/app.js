/**
 * Основной файл JavaScript для приложения планирования перевозок животных
 */

// Глобальные переменные
let appState = {
    user: null,
    settings: {},
    notifications: []
};

// Инициализация приложения
$(document).ready(function() {
    console.log('Приложение инициализировано');
    
    // Проверяем авторизацию
    checkAuth();
    
    // Загружаем настройки
    loadSettings();
    
    // Настраиваем обработчики событий
    setupEventHandlers();
    
    // Инициализируем компоненты
    initComponents();
    
    // Проверяем уведомления
    checkNotifications();
});

/**
 * Проверка авторизации
 */
function checkAuth() {
    const token = localStorage.getItem('auth_token');
    if (token) {
        // Проверяем токен (в реальном приложении здесь будет запрос к серверу)
        appState.user = {
            id: 1,
            name: 'Оператор',
            role: 'operator'
        };
        updateUIForAuth(true);
    } else {
        updateUIForAuth(false);
    }
}

/**
 * Обновление UI в зависимости от авторизации
 */
function updateUIForAuth(isAuthenticated) {
    if (isAuthenticated) {
        $('.auth-required').show();
        $('.auth-not-required').hide();
        $('#userName').text(appState.user.name);
    } else {
        $('.auth-required').hide();
        $('.auth-not-required').show();
    }
}

/**
 * Загрузка настроек приложения
 */
function loadSettings() {
    // Загружаем из localStorage или используем настройки по умолчанию
    const savedSettings = localStorage.getItem('app_settings');
    if (savedSettings) {
        appState.settings = JSON.parse(savedSettings);
    } else {
        appState.settings = {
            theme: 'light',
            language: 'ru',
            notifications: true,
            autoRefresh: true,
            defaultDateRange: 'week'
        };
        saveSettings();
    }
    
    applySettings();
}

/**
 * Сохранение настроек
 */
function saveSettings() {
    localStorage.setItem('app_settings', JSON.stringify(appState.settings));
}

/**
 * Применение настроек
 */
function applySettings() {
    // Тема
    if (appState.settings.theme === 'dark') {
        $('body').addClass('dark-theme');
    } else {
        $('body').removeClass('dark-theme');
    }
    
    // Автообновление
    if (appState.settings.autoRefresh) {
        startAutoRefresh();
    }
}

/**
 * Настройка обработчиков событий
 */
function setupEventHandlers() {
    // Глобальные обработчики кликов
    $(document).on('click', '.confirm-action', function(e) {
        e.preventDefault();
        const message = $(this).data('confirm') || 'Вы уверены?';
        const url = $(this).attr('href');
        const method = $(this).data('method') || 'GET';
        
        if (confirm(message)) {
            if (method === 'GET' && url) {
                window.location.href = url;
            } else {
                // Обработка других методов
                console.log('Action confirmed:', method, url);
            }
        }
    });
    
    // Обработчик для кнопок загрузки
    $(document).on('click', '.btn-loading', function() {
        const $btn = $(this);
        $btn.prop('disabled', true);
        $btn.html('<span class="spinner-border spinner-border-sm" role="status"></span> Загрузка...');
    });
    
    // Обработчик для всплывающих подсказок
    $(document).on('mouseenter', '[data-bs-toggle="tooltip"]', function() {
        $(this).tooltip('show');
    });
    
    // Обработчик модальных окон
    $(document).on('shown.bs.modal', '.modal', function() {
        const $modal = $(this);
        const autofocus = $modal.find('[autofocus]');
        if (autofocus.length) {
            autofocus.focus();
        }
    });
}

/**
 * Инициализация компонентов
 */
function initComponents() {
    // Инициализация tooltips
    $('[data-bs-toggle="tooltip"]').tooltip({
        trigger: 'hover',
        placement: 'top'
    });
    
    // Инициализация popovers
    $('[data-bs-toggle="popover"]').popover();
    
    // Инициализация таблиц с сортировкой
    initSortableTables();
    
    // Инициализация форм с валидацией
    initFormValidation();
    
    // Инициализация графиков
    initCharts();
}

/**
 * Инициализация сортируемых таблиц
 */
function initSortableTables() {
    $('.sortable-table th[data-sort]').on('click', function() {
        const $th = $(this);
        const $table = $th.closest('table');
        const sortKey = $th.data('sort');
        const isAsc = !$th.hasClass('sort-asc');
        
        // Сбрасываем сортировку у других колонок
        $table.find('th').removeClass('sort-asc sort-desc');
        
        // Устанавливаем направление сортировки
        $th.addClass(isAsc ? 'sort-asc' : 'sort-desc');
        
        // Сортируем таблицу
        sortTable($table, sortKey, isAsc);
    });
}

/**
 * Сортировка таблицы
 */
function sortTable($table, sortKey, isAsc = true) {
    const $tbody = $table.find('tbody');
    const rows = $tbody.find('tr').get();
    
    rows.sort(function(a, b) {
        const aValue = $(a).find(`td[data-sort="${sortKey}"]`).data('sort-value') || 
                      $(a).find(`td[data-sort="${sortKey}"]`).text();
        const bValue = $(b).find(`td[data-sort="${sortKey}"]`).data('sort-value') || 
                      $(b).find(`td[data-sort="${sortKey}"]`).text();
        
        // Пытаемся сравнить как числа
        const aNum = parseFloat(aValue);
        const bNum = parseFloat(bValue);
        
        if (!isNaN(aNum) && !isNaN(bNum)) {
            return isAsc ? aNum - bNum : bNum - aNum;
        }
        
        // Иначе сравниваем как строки
        return isAsc ? aValue.localeCompare(bValue) : bValue.localeCompare(aValue);
    });
    
    $.each(rows, function(index, row) {
        $tbody.append(row);
    });
}

/**
 * Инициализация валидации форм
 */
function initFormValidation() {
    // Используем встроенную валидацию Bootstrap 5
    const forms = document.querySelectorAll('.needs-validation');
    
    Array.from(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            
            form.classList.add('was-validated');
        }, false);
    });
}

/**
 * Инициализация графиков
 */
function initCharts() {
    // Инициализация будет выполнена на конкретных страницах
    console.log('Charts system ready');
}

/**
 * Запуск автообновления данных
 */
function startAutoRefresh() {
    // Обновляем каждые 30 секунд
    setInterval(function() {
        if (document.visibilityState === 'visible') {
            refreshData();
        }
    }, 30000);
}

/**
 * Обновление данных на странице
 */
function refreshData() {
    // Обновляем только если на странице есть компоненты, которые нужно обновлять
    if ($('.auto-refresh').length) {
        console.log('Auto-refreshing data...');
        // Здесь будет логика обновления конкретных компонентов
    }
}

/**
 * Проверка уведомлений
 */
function checkNotifications() {
    // Проверяем уведомления каждую минуту
    setInterval(function() {
        if (appState.user && appState.settings.notifications) {
            fetchNotifications();
        }
    }, 60000);
    
    // Первоначальная загрузка
    if (appState.user && appState.settings.notifications) {
        fetchNotifications();
    }
}

/**
 * Загрузка уведомлений
 */
function fetchNotifications() {
    $.ajax({
        url: '/api/notifications',
        type: 'GET',
        success: function(notifications) {
            appState.notifications = notifications;
            updateNotificationBadge();
            showNewNotifications(notifications);
        }
    });
}

/**
 * Обновление бейджа уведомлений
 */
function updateNotificationBadge() {
    const unreadCount = appState.notifications.filter(n => !n.read).length;
    const $badge = $('#notificationBadge');
    
    if (unreadCount > 0) {
        $badge.text(unreadCount).show();
    } else {
        $badge.hide();
    }
}

/**
 * Показать новые уведомления
 */
function showNewNotifications(notifications) {
    const newNotifications = notifications.filter(n => !n.read && !n.shown);
    
    newNotifications.forEach(function(notification) {
        showNotificationToast(notification);
        notification.shown = true;
    });
}

/**
 * Показать тост-уведомление
 */
function showNotificationToast(notification) {
    const toastHtml = `
        <div class="toast" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="toast-header">
                <strong class="me-auto">${notification.title}</strong>
                <small class="text-muted">только что</small>
                <button type="button" class="btn-close" data-bs-dismiss="toast"></button>
            </div>
            <div class="toast-body">
                ${notification.message}
            </div>
        </div>
    `;
    
    $('#notificationToasts').append(toastHtml);
    $('.toast').toast('show');
}

/**
 * Показать модальное окно загрузки
 */
function showLoadingModal(message = 'Загрузка...') {
    $('#loadingModal .modal-body').text(message);
    $('#loadingModal').modal('show');
}

/**
 * Скрыть модальное окно загрузки
 */
function hideLoadingModal() {
    $('#loadingModal').modal('hide');
}

/**
 * Показать уведомление об успехе
 */
function showSuccess(message, title = 'Успешно') {
    Swal.fire({
        icon: 'success',
        title: title,
        text: message,
        timer: 3000,
        showConfirmButton: false
    });
}

/**
 * Показать уведомление об ошибке
 */
function showError(message, title = 'Ошибка') {
    Swal.fire({
        icon: 'error',
        title: title,
        text: message,
        confirmButtonText: 'OK'
    });
}

/**
 * Показать предупреждение
 */
function showWarning(message, title = 'Внимание') {
    Swal.fire({
        icon: 'warning',
        title: title,
        text: message,
        confirmButtonText: 'Понятно'
    });
}

/**
 * Запросить подтверждение
 */
function askConfirmation(message, title = 'Подтверждение') {
    return Swal.fire({
        title: title,
        text: message,
        icon: 'question',
        showCancelButton: true,
        confirmButtonText: 'Да',
        cancelButtonText: 'Нет'
    });
}

/**
 * Форматирование числа
 */
function formatNumber(number, decimals = 0) {
    return new Intl.NumberFormat('ru-RU', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    }).format(number);
}

/**
 * Форматирование даты
 */
function formatDate(date, format = 'short') {
    const d = new Date(date);
    
    if (format === 'short') {
        return d.toLocaleDateString('ru-RU');
    } else if (format === 'long') {
        return d.toLocaleDateString('ru-RU', {
            weekday: 'long',
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });
    } else if (format === 'datetime') {
        return d.toLocaleString('ru-RU');
    }
    
    return d.toLocaleDateString('ru-RU');
}

/**
 * Форматирование времени
 */
function formatTime(date) {
    const d = new Date(date);
    return d.toLocaleTimeString('ru-RU', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

/**
 * Расчет расстояния между координатами (формула гаверсинусов)
 */
function calculateDistance(lat1, lon1, lat2, lon2) {
    const R = 6371; // Радиус Земли в км
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const a = 
        Math.sin(dLat/2) * Math.sin(dLat/2) +
        Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * 
        Math.sin(dLon/2) * Math.sin(dLon/2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    return R * c;
}

/**
 * Расчет времени в пути
 */
function calculateTravelTime(distance, avgSpeed = 60) {
    const timeHours = distance / avgSpeed;
    const hours = Math.floor(timeHours);
    const minutes = Math.round((timeHours - hours) * 60);
    
    if (hours > 0) {
        return `${hours} ч ${minutes} мин`;
    } else {
        return `${minutes} мин`;
    }
}

/**
 * Валидация файла Excel
 */
function validateExcelFile(file) {
    const allowedExtensions = ['.xlsx', '.xls'];
    const maxSize = 16 * 1024 * 1024; // 16 MB
    
    // Проверка расширения
    const extension = file.name.toLowerCase().substring(file.name.lastIndexOf('.'));
    if (!allowedExtensions.includes(extension)) {
        return {
            valid: false,
            message: 'Допустимы только файлы Excel (.xlsx, .xls)'
        };
    }
    
    // Проверка размера
    if (file.size > maxSize) {
        return {
            valid: false,
            message: 'Файл слишком большой. Максимальный размер: 16 MB'
        };
    }
    
    return {
        valid: true,
        message: 'Файл валиден'
    };
}

/**
 * Загрузка файла с прогрессом
 */
function uploadFileWithProgress(url, file, onProgress, onSuccess, onError) {
    const formData = new FormData();
    formData.append('file', file);
    
    const xhr = new XMLHttpRequest();
    
    xhr.upload.addEventListener('progress', function(e) {
        if (e.lengthComputable) {
            const percent = Math.round((e.loaded / e.total) * 100);
            onProgress(percent);
        }
    });
    
    xhr.addEventListener('load', function() {
        if (xhr.status === 200) {
            onSuccess(JSON.parse(xhr.responseText));
        } else {
            onError(xhr.statusText);
        }
    });
    
    xhr.addEventListener('error', function() {
        onError('Ошибка сети');
    });
    
    xhr.open('POST', url);
    xhr.send(formData);
}

/**
 * Создание CSV из данных
 */
function createCSV(data, headers) {
    let csv = '';
    
    // Заголовки
    if (headers) {
        csv += headers.map(h => `"${h}"`).join(';') + '\n';
    }
    
    // Данные
    data.forEach(row => {
        const values = headers ? headers.map(h => row[h]) : Object.values(row);
        csv += values.map(v => `"${v}"`).join(';') + '\n';
    });
    
    return csv;
}

/**
 * Скачивание файла
 */
function downloadFile(content, filename, contentType) {
    const blob = new Blob([content], { type: contentType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

/**
 * Копирование в буфер обмена
 */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showSuccess('Скопировано в буфер обмена');
    }, function() {
        // Fallback для старых браузеров
        const textarea = document.createElement('textarea');
        textarea.value = text;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        showSuccess('Скопировано в буфер обмена');
    });
}

/**
 * Генерация уникального ID
 */
function generateId() {
    return Date.now().toString(36) + Math.random().toString(36).substr(2);
}

/**
 * Дебаунс функции
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Троттлинг функции
 */
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Экспорт глобальных функций
window.app = {
    showLoading: showLoadingModal,
    hideLoading: hideLoadingModal,
    showSuccess: showSuccess,
    showError: showError,
    showWarning: showWarning,
    askConfirmation: askConfirmation,
    formatNumber: formatNumber,
    formatDate: formatDate,
    formatTime: formatTime,
    calculateDistance: calculateDistance,
    calculateTravelTime: calculateTravelTime,
    validateExcelFile: validateExcelFile,
    uploadFile: uploadFileWithProgress,
    createCSV: createCSV,
    downloadFile: downloadFile,
    copyToClipboard: copyToClipboard,
    generateId: generateId,
    debounce: debounce,
    throttle: throttle
};