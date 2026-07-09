// public/js/students.js
document.addEventListener('DOMContentLoaded', () => {
  // Список учеников
  const listEl = document.getElementById('students-list');
  if (listEl) loadStudents(listEl);

  // Форма добавления/редактирования
  const formEl = document.getElementById('student-form');
  if (formEl) initStudentForm(formEl);

  // Карточка ученика
  const cardEl = document.querySelector('.student-card');
  if (cardEl) loadStudentCard(cardEl.dataset.id);
});

async function loadStudents(container) {
  try {
    const students = await api.get('/api/students/');
    if (students.length === 0) {
      container.innerHTML = '<p>Нет учеников</p>';
      return;
    }
    container.innerHTML = students.map(s => `
      <div class="student-card" onclick="location.href='/students/${s.id}'">
        <h3>${s.first_name} ${s.last_name}</h3>
        <p>${s.subjects}</p>
      </div>
    `).join('');
  } catch (e) {
    showToast(`Ошибка загрузки: ${e.message}`, 'error');
  }
}

async function loadStudentCard(id) {
  try {
    const s = await api.get(`/api/students/${id}`);
    document.getElementById('studentName').textContent = `${s.first_name} ${s.last_name}`;
    document.getElementById('subjects').textContent = s.subjects;
    document.getElementById('parentName').textContent = s.parent_name;
    document.getElementById('phone').textContent = s.phone;
    document.getElementById('tg').textContent = s.tg_account;
    // Загружаем историю занятий (если нужно)
    const lessons = await api.get(`/api/lessons?student_id=${id}`);
    const tbody = document.querySelector('.lessons-history tbody');
    tbody.innerHTML = lessons.map(l => `
      <tr>
        <td>${new Date(l.scheduled_time).toLocaleString()}</td>
        <td>${l.status}</td>
      </tr>
    `).join('');
  } catch (e) {
    showToast(`Ошибка: ${e.message}`, 'error');
  }
}

function initStudentForm(form) {
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    // Убираем пустые поля
    Object.keys(data).forEach(k => { if (!data[k]) delete data[k]; });
    const id = form.dataset.id; // если редактирование, id хранится в атрибуте
    try {
      if (id) {
        await api.patch(`/api/students/${id}`, data);
      } else {
        await api.post('/api/students/', data);
      }
      showToast('Сохранено', 'success');
      location.href = '/students';
    } catch (err) {
      showToast(`Ошибка: ${err.message}`, 'error');
    }
  });
}