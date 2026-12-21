export const DAYS = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье'];
export const DAYS_SHORT = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];

export const STATUS_LABELS = {
  scheduled: 'Запланировано',
  conducted: 'Проведено',
  cancelled_teacher: 'Отменено (вы)',
  cancelled_student: 'Отменено (ученик)',
  missed_teacher: 'Пропуск',
};

export const HOMEWORK_LABELS = {
  none: '—',
  assigned: 'ДЗ задано',
  done: 'ДЗ сдано',
};

export function fmtDate(iso) {
  return new Date(iso).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', weekday: 'short' });
}

export function fmtTime(iso) {
  return new Date(iso).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
}

export function fmtDateTime(iso) {
  return `${fmtDate(iso)}, ${fmtTime(iso)}`;
}

export function dateKey(iso) {
  return new Date(iso).toISOString().split('T')[0];
}

export function toLocalInputValue(iso) {
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
