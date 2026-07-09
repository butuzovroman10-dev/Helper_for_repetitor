// public/js/dashboard.js
document.addEventListener('DOMContentLoaded', async () => {
  const dates = Array.from(document.querySelectorAll('.day-header')).map(th => th.dataset.date);
  if (dates.length === 0) return;
  const startDate = dates[0];
  const endDate = dates[dates.length - 1];
  try {
    const lessons = await api.get(`/api/lessons?start=${startDate}&end=${endDate}`);
    renderLessons(lessons);
  } catch (e) {
    showToast(`Ошибка загрузки расписания: ${e.message}`, 'error');
  }
});

function renderLessons(lessons) {
  // Очищаем ячейки
  document.querySelectorAll('.day-cell').forEach(cell => cell.innerHTML = '');

  lessons.forEach(lesson => {
    const date = new Date(lesson.scheduled_time).toISOString().split('T')[0];
    const time = new Date(lesson.scheduled_time).toTimeString().slice(0, 5);
    const cell = document.querySelector(`.day-cell[data-date="${date}"][data-time="${time}"]`);
    if (!cell) return;

    const card = document.createElement('div');
    card.className = `lesson-card status-${lesson.status}`;
    card.dataset.id = lesson.id;
    card.dataset.status = lesson.status;
    card.innerHTML = `
      <strong>${lesson.student_name || 'Ученик'}</strong>
      <div class="lesson-actions">
        <button class="action-btn" data-action="conducted">Пр</button>
        <button class="action-btn" data-action="homework">ДЗ</button>
        <button class="action-btn" data-action="completed">Вып</button>
      </div>
    `;
    cell.appendChild(card);
  });

  attachLessonActions();
  initSelection(); // selection.js
}

function attachLessonActions() {
  document.querySelectorAll('.action-btn').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.stopPropagation();
      const card = e.target.closest('.lesson-card');
      const lessonId = card.dataset.id;
      const action = e.target.dataset.action;
      try {
        await api.patch(`/api/lessons/${lessonId}/status`, { action });
        // Обновляем визуально без перезагрузки
        const statusMap = {
          conducted: 'conducted',
          homework: 'homework_assigned',
          completed: 'homework_done',
        };
        card.dataset.status = statusMap[action] || card.dataset.status;
        card.className = `lesson-card status-${card.dataset.status}`;
        showToast('Обновлено', 'success');
      } catch (err) {
        showToast(`Ошибка: ${err.message}`, 'error');
      }
    });
  });
}