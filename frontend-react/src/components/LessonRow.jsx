import { STATUS_LABELS, HOMEWORK_LABELS, fmtDateTime } from '../utils.js';

const STATUS_BADGE = {
  scheduled: 'badge-blue',
  conducted: 'badge-green',
  cancelled_teacher: 'badge-red',
  cancelled_student: 'badge-orange',
  missed_teacher: 'badge-gray',
};

export default function LessonRow({ lesson, studentName, actions, selected, onSelect }) {
  return (
    <div className={`lesson-row ${selected ? 'selected' : ''}`}>
      {onSelect && (
        <input type="checkbox" checked={selected} onChange={() => onSelect(lesson.id)} />
      )}
      <div className="lesson-info">
        <div className="lesson-title">{studentName || lesson.student_name || ''}</div>
        <div className="lesson-meta">
          {fmtDateTime(lesson.scheduled_time)} · {lesson.duration_minutes} мин
          {lesson.recurrence_total > 1 && ` · ${lesson.recurrence_index}/${lesson.recurrence_total}`}
        </div>
      </div>
      <div className="lesson-badges">
        <span className={`badge ${STATUS_BADGE[lesson.status] || 'badge-gray'}`}>
          {STATUS_LABELS[lesson.status] || lesson.status}
        </span>
        {lesson.status === 'conducted' && lesson.homework_status !== 'none' && (
          <span className={`badge ${lesson.homework_status === 'done' ? 'badge-green' : 'badge-blue'}`}>
            {HOMEWORK_LABELS[lesson.homework_status]}
          </span>
        )}
        {lesson.status === 'conducted' && !lesson.paid && (
          <span className="badge badge-orange">не оплачено</span>
        )}
      </div>
      {actions && <div className="lesson-actions">{actions}</div>}
    </div>
  );
}
