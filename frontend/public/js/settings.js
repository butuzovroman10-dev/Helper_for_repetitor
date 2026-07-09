document.addEventListener('DOMContentLoaded', () => {
  // Привязка Google Sheets
  const bindBtn = document.getElementById('bindSheet');
  if (bindBtn) {
    bindBtn.addEventListener('click', async () => {
      const sheetId = document.getElementById('sheetId').value;
      try {
        await api.patch('/api/profile/sheet', { sheet_id: sheetId });
        showToast('Таблица привязана', 'success');
      } catch (err) {
        showToast(`Ошибка: ${err.message}`, 'error');
      }
    });
  }

  // Переключение темы
  const toggleThemeBtn = document.getElementById('toggleTheme');
  if (toggleThemeBtn) {
    toggleThemeBtn.addEventListener('click', () => {
      document.body.classList.toggle('dark');
      const isDark = document.body.classList.contains('dark');
      document.cookie = `theme=${isDark ? 'dark' : 'light'}; path=/`;
      toggleThemeBtn.textContent = isDark ? 'Сменить на светлую' : 'Сменить на тёмную';
    });
  }
});