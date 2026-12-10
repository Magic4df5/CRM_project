document.addEventListener('DOMContentLoaded', () => {
    // --- 1. АНИМАЦИЯ СНЕГА ---
    const canvas = document.getElementById('snow-canvas');
    if (canvas) {
        const ctx = canvas.getContext('2d');
        let width = canvas.width = window.innerWidth;
        let height = canvas.height = window.innerHeight;
        window.addEventListener('resize', () => {
            width = canvas.width = window.innerWidth;
            height = canvas.height = window.innerHeight;
        });

        const snowflakes = Array.from({ length: 85 }, () => ({
            x: Math.random() * width,
            y: Math.random() * height,
            radius: Math.random() * 2.4 + 0.8,
            speedY: Math.random() * 0.8 + 0.3,
            speedX: Math.random() * 0.4 - 0.2,
            opacity: Math.random() * 0.5 + 0.2
        }));

        function animateSnow() {
            ctx.clearRect(0, 0, width, height);
            for (const f of snowflakes) {
                f.y += f.speedY;
                f.x += f.speedX;
                if (f.y > height) f.y = -5;
                if (f.x > width) f.x = 0;
                if (f.x < 0) f.x = width;
                ctx.globalAlpha = f.opacity;
                ctx.fillStyle = '#efe6fa';
                ctx.beginPath();
                ctx.arc(f.x, f.y, f.radius, 0, Math.PI * 2);
                ctx.fill();
            }
            requestAnimationFrame(animateSnow);
        }
        animateSnow();
    }

    // --- 2. ЛОГИКА КАНБАН-ДОСКИ, JWT И DRAG-AND-DROP ---
    const board = document.getElementById('kanban-board');
    if (!board) return;

    // Сохраняем JWT токен в localStorage и используем в заголовке Authorization: Bearer
    const serverToken = board.dataset.token;
    if (serverToken) {
        localStorage.setItem('jwt_token', serverToken);
    }
    const getAuthHeaders = () => ({
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('jwt_token') || ''}`
    });

    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => localStorage.removeItem('jwt_token'));
    }

    let draggedCard = null;
    let sourceContainer = null;

    function updateCounters() {
        ['Todo', 'In Progress', 'Done'].forEach(status => {
            const col = document.getElementById(`col-${status}`);
            const counter = document.getElementById(`count-${status}`);
            if (col && counter) counter.textContent = col.children.length;
        });
    }

    function createTaskElement(task) {
        const card = document.createElement('div');
        card.className = 'task-card';
        card.draggable = true;
        card.dataset.id = task.id;
        card.dataset.status = task.status;

        const attachmentHtml = task.attachment
            ? `<div class="task-attachment">📎 ${task.attachment}</div>`
            : '';

        card.innerHTML = `
            <div class="task-card-title">${task.title}</div>
            ${attachmentHtml}
            <div class="task-card-meta">
                <span class="priority-badge priority-${task.priority}">${task.priority}</span>
                <label class="upload-label" title="Прикрепить файл">
                    📎 Файл
                    <input type="file" class="task-file-input" hidden>
                </label>
                <span>${task.assignee_name || 'Без исполнителя'}</span>
            </div>
        `;

        // Загрузка файла при выборе
        const fileInput = card.querySelector('.task-file-input');
        fileInput.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (!file) return;

            const formData = new FormData();
            formData.append('file', file);

            const res = await fetch(`/api/tasks/${task.id}/upload`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${localStorage.getItem('jwt_token') || ''}`
                },
                body: formData
            });

            if (res.ok) {
                loadTasks();
            } else {
                const err = await res.json();
                alert(err.error || 'Ошибка загрузки файла');
            }
        });

        card.addEventListener('dragstart', () => {
            draggedCard = card;
            sourceContainer = card.parentElement;
            setTimeout(() => card.classList.add('dragging'), 0);
        });

        card.addEventListener('dragend', () => {
            card.classList.remove('dragging');
            draggedCard = null;
        });

        return card;
    }


    async function loadTasks() {
        try {
            const res = await fetch('/api/tasks', { headers: getAuthHeaders() });
            if (!res.ok) throw new Error('Ошибка загрузки задач');
            const data = await res.json();

            ['Todo', 'In Progress', 'Done'].forEach(st => {
                document.getElementById(`col-${st}`).innerHTML = '';
            });

            data.items.forEach(task => {
                const targetCol = document.getElementById(`col-${task.status}`);
                if (targetCol) targetCol.appendChild(createTaskElement(task));
            });
            updateCounters();
        } catch (err) {
            console.error(err);
        }
    }

    // Настройка зон сброса (Drag-and-Drop)
    document.querySelectorAll('.kanban-column').forEach(column => {
        const newStatus = column.dataset.status;
        const dropZone = column.querySelector('.kanban-tasks');

        column.addEventListener('dragover', e => {
            e.preventDefault();
            column.classList.add('drag-over');
        });

        column.addEventListener('dragleave', () => {
            column.classList.remove('drag-over');
        });

        column.addEventListener('drop', async e => {
            e.preventDefault();
            column.classList.remove('drag-over');
            if (!draggedCard) return;

            const card = draggedCard;
            const prevContainer = sourceContainer;
            const oldStatus = card.dataset.status;
            const taskId = card.dataset.id;

            if (oldStatus === newStatus) return;

            // Оптимистично перемещаем в DOM
            dropZone.appendChild(card);
            card.dataset.status = newStatus;
            updateCounters();

            try {
                const res = await fetch(`/api/tasks/${taskId}`, {
                    method: 'PUT',
                    headers: getAuthHeaders(),
                    body: JSON.stringify({ status: newStatus })
                });

                if (!res.ok) {
                    const errData = await res.json();
                    throw new Error(errData.error || 'Сервер отклонил изменение статуса');
                }
            } catch (err) {
                // Откатываем карточку назад при ошибке сервера
                alert(`Не удалось обновить статус: ${err.message}`);
                prevContainer.appendChild(card);
                card.dataset.status = oldStatus;
                updateCounters();
            }
        });
    });

    // --- 3. МОДАЛЬНОЕ ОКНО СОЗДАНИЯ ЗАДАЧИ ---
    const createModal = document.getElementById('create-task-modal');
    const openCreateBtn = document.getElementById('open-create-task-btn');
    const closeCreateBtn = document.getElementById('close-create-modal');
    const createForm = document.getElementById('create-task-form');

    if (openCreateBtn && createModal) {
        openCreateBtn.addEventListener('click', () => createModal.classList.remove('hidden'));
        closeCreateBtn.addEventListener('click', () => createModal.classList.add('hidden'));
        createForm.addEventListener('submit', async e => {
            e.preventDefault();
            const title = document.getElementById('task-title').value;
            const priority = document.getElementById('task-priority').value;

            const res = await fetch('/api/tasks', {
                method: 'POST',
                headers: getAuthHeaders(),
                body: JSON.stringify({ title, priority, project_id: 1 })
            });

            if (res.ok) {
                createForm.reset();
                createModal.classList.add('hidden');
                loadTasks();
            } else {
                const data = await res.json();
                alert(data.error || 'Ошибка создания задачи');
            }
        });
    }

    // --- 4. КНОПКА «СОВЕТ ОТ ИИ» ---
    const aiBtn = document.getElementById('ai-advice-btn');
    const aiModal = document.getElementById('ai-modal');
    const aiBody = document.getElementById('ai-modal-body');
    const closeAiBtn = document.getElementById('close-ai-modal');

    function formatMarkdownToHtml(text) {
        const safeText = text
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');

        return safeText
            .replace(/\*\*(.+?)\*\*/g, '<strong class="ai-highlight">$1</strong>')
            .replace(/\*(.+?)\*/g, '<em class="ai-italic">$1</em>')
            .split('\n\n')
            .map(p => `<p class="ai-paragraph">${p.replace(/\n/g, '<br>')}</p>`)
            .join('');
    }

    if (aiBtn && aiModal) {
        aiBtn.addEventListener('click', async () => {
            aiBody.innerHTML = '<p class="ai-paragraph">⏳ ИИ анализирует ваши задачи со статусом "In Progress"...</p>';
            aiModal.classList.remove('hidden');

            try {
                const res = await fetch('/api/ai/advice', { headers: getAuthHeaders() });
                const data = await res.json();
                if (res.ok) {
                    aiBody.innerHTML = `<div class="ai-advice-card">${formatMarkdownToHtml(data.advice)}</div>`;
                } else {
                    aiBody.textContent = data.error || 'Ошибка ИИ-сервиса';
                }
            } catch (e) {
                aiBody.textContent = 'Ошибка соединения с сервером.';
            }
        });
        closeAiBtn.addEventListener('click', () => aiModal.classList.add('hidden'));
    }

    loadTasks();
});
