import { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../api.js';
import { STATUS_LABELS } from '../utils.js';

const HOUR_START = 7;
const HOUR_END = 24;
const HOUR_PX = 60;
const SNAP_MIN = 15;
const MIN_DURATION = 30;
const GUTTER = 56;

const pad = (n) => String(n).padStart(2, '0');
const DAY_NAMES = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
const MONTHS = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
                'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];

function mondayOf(date) {
  const d = new Date(date);
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  d.setHours(0, 0, 0, 0);
  return d;
}

function dateKey(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function localISO(d) {
  return `${dateKey(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}:00`;
}

function fmtRange(start, durationMin) {
  const end = new Date(start.getTime() + durationMin * 60000);
  return `${pad(start.getHours())}:${pad(start.getMinutes())} – ${pad(end.getHours())}:${pad(end.getMinutes())}`;
}

/** Раскладка блоков дня по колонкам при пересечениях (как в Google Calendar). */
function layoutDay(lessons) {
  const sorted = [...lessons].sort((a, b) =>
    new Date(a.scheduled_time) - new Date(b.scheduled_time) || b.duration_minutes - a.duration_minutes);
  const result = [];
  let cluster = [];
  let clusterEnd = null;

  const flush = () => {
    const cols = [];
    for (const l of cluster) {
      const start = new Date(l.scheduled_time).getTime();
      let placed = false;
      for (let c = 0; c < cols.length; c++) {
        if (cols[c] <= start) { cols[c] = start + l.duration_minutes * 60000; result.push({ ...l, col: c, cols: 0 }); placed = true; break; }
      }
      if (!placed) { result.push({ ...l, col: cols.length, cols: 0 }); cols.push(start + l.duration_minutes * 60000); }
    }
    const n = Math.max(...result.slice(-cluster.length).map((x) => x.col)) + 1;
    for (let i = result.length - cluster.length; i < result.length; i++) result[i].cols = n;
  };

  for (const l of sorted) {
    const start = new Date(l.scheduled_time).getTime();
    if (clusterEnd !== null && start < clusterEnd) {
      cluster.push(l);
      clusterEnd = Math.max(clusterEnd, start + l.duration_minutes * 60000);
    } else {
      if (cluster.length) flush();
      cluster = [l];
      clusterEnd = start + l.duration_minutes * 60000;
    }
  }
  if (cluster.length) flush();
  return result;
}

export default function Calendar() {
  const [weekStart, setWeekStart] = useState(() => mondayOf(new Date()));
  const [lessons, setLessons] = useState([]);
  const [students, setStudents] = useState({});
  const [error, setError] = useState('');
  const [drag, setDrag] = useState(null); // {id, mode, origStart, origDur, dMin, dDay, dayWidth}
  const bodyRef = useRef(null);
  const dayWidthRef = useRef(100);

  const load = useCallback(async () => {
    try {
      const end = new Date(weekStart);
      end.setDate(end.getDate() + 7);
      const [l, sts] = await Promise.all([
        api.get(`/api/lessons/?start=${dateKey(weekStart)}&end=${dateKey(end)}`),
        api.get('/api/students/'),
      ]);
      setLessons(l);
      setStudents(Object.fromEntries(sts.map((s) => [s.id, `${s.first_name} ${s.last_name || ''}`.trim()])));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, [weekStart]);

  useEffect(() => { load(); }, [load]);

  // Ширина одного дня для пересчёта dx в сдвиг по дням
  useEffect(() => {
    const measure = () => {
      // Игнорируем нулевую ширину: панель может быть скрыта при монтировании
      if (bodyRef.current && bodyRef.current.clientWidth > 100) {
        dayWidthRef.current = (bodyRef.current.clientWidth - GUTTER) / 7;
      }
    };
    measure();
    window.addEventListener('resize', measure);
    return () => window.removeEventListener('resize', measure);
  }, []);

  // Свежая ширина колонки в момент начала перетаскивания
  const remeasure = () => {
    if (bodyRef.current && bodyRef.current.clientWidth > 100) {
      dayWidthRef.current = (bodyRef.current.clientWidth - GUTTER) / 7;
    }
  };

  const startDrag = (e, lesson, mode) => {
    e.preventDefault();
    e.stopPropagation();
    remeasure();
    setDrag({
      id: lesson.id, mode,
      origStart: new Date(lesson.scheduled_time),
      origDur: lesson.duration_minutes,
      dMin: 0, dDay: 0,
      startX: e.clientX, startY: e.clientY,
    });
  };

  useEffect(() => {
    if (!drag) return;
    const onMove = (e) => {
      setDrag((d) => {
        if (!d) return d;
        if (d.mode === 'resize') {
          const delta = Math.round(((e.clientY - d.startY) / HOUR_PX * 60) / SNAP_MIN) * SNAP_MIN;
          return { ...d, dMin: Math.max(MIN_DURATION - d.origDur, delta), dDay: 0 };
        }
        const dMin = Math.round(((e.clientY - d.startY) / HOUR_PX * 60) / SNAP_MIN) * SNAP_MIN;
        const dDay = Math.round((e.clientX - d.startX) / dayWidthRef.current);
        return { ...d, dMin, dDay };
      });
    };
    const onUp = async () => {
      const d = drag;
      setDrag(null);
      if (!d || (d.dMin === 0 && d.dDay === 0)) return;
      try {
        if (d.mode === 'resize') {
          await api.patch(`/api/lessons/${d.id}`, { duration_minutes: d.origDur + d.dMin });
        } else {
          const next = new Date(d.origStart.getTime() + d.dDay * 86400000 + d.dMin * 60000);
          if (next.getTime() <= Date.now()) {
            setError('Нельзя переносить занятие в прошлое');
            return;
          }
          await api.patch(`/api/lessons/${d.id}`, { scheduled_time: localISO(next) });
        }
        await load();
      } catch (err) {
        setError(err.message);
      }
    };
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    return () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
    };
  }, [drag, load]);

  const days = Array.from({ length: 7 }, (_, i) => {
    const d = new Date(weekStart);
    d.setDate(d.getDate() + i);
    return d;
  });
  const todayKey = dateKey(new Date());
  const hours = Array.from({ length: HOUR_END - HOUR_START }, (_, i) => HOUR_START + i);

  const draftOf = (l) => {
    if (!drag || drag.id !== l.id) return null;
    if (drag.mode === 'resize') {
      return { start: new Date(l.scheduled_time), dur: drag.origDur + drag.dMin };
    }
    return {
      start: new Date(drag.origStart.getTime() + drag.dDay * 86400000 + drag.dMin * 60000),
      dur: drag.origDur,
    };
  };

  const byDay = {};
  for (const l of lessons) {
    const draft = draftOf(l);
    // Блок рендерим в дне своего (возможно, перетаскиваемого) положения
    const pos = draft ? draft.start : new Date(l.scheduled_time);
    const wrapped = {
      ...l,
      scheduled_time: pos,
      duration_minutes: draft ? draft.dur : l.duration_minutes,
    };
    const k = dateKey(pos);
    (byDay[k] = byDay[k] || []).push(wrapped);
  }

  // Текущее время — красная линия (как в Google Calendar)
  const now = new Date();
  const nowInWeek = now >= weekStart && now < new Date(weekStart.getTime() + 7 * 86400000);
  const nowTop = ((now.getHours() * 60 + now.getMinutes()) - HOUR_START * 60) / 60 * HOUR_PX;

  const blockGeometry = (start, dur) => ({
    top: ((start.getHours() * 60 + start.getMinutes()) - HOUR_START * 60) / 60 * HOUR_PX,
    height: Math.max(22, dur / 60 * HOUR_PX - 3),
  });

  const weekLabel = `${weekStart.getDate()} ${MONTHS[weekStart.getMonth()]} — ` +
    `${days[6].getDate()} ${MONTHS[days[6].getMonth()]} ${days[6].getFullYear()}`;

  return (
    <div>
      <div className="page-head">
        <h1>Календарь <span className="muted week-label">{weekLabel}</span></h1>
        <div>
          <button className="btn" onClick={() => setWeekStart(mondayOf(new Date()))}>Сегодня</button>
          <button className="btn" onClick={() => setWeekStart(new Date(weekStart.getTime() - 7 * 86400000))}>‹</button>
          <button className="btn" onClick={() => setWeekStart(new Date(weekStart.getTime() + 7 * 86400000))}>›</button>
        </div>
      </div>
      {error && <div className="alert alert-error">{error}</div>}

      <div className="cal" ref={bodyRef}>
        <div className="cal-head">
          <div className="cal-gutter" />
          {days.map((d, i) => (
            <div key={i} className={`cal-day-head ${dateKey(d) === todayKey ? 'today' : ''}`}>
              <div className="cal-dow">{DAY_NAMES[i].toUpperCase()}</div>
              <div className="cal-date">{d.getDate()}</div>
            </div>
          ))}
        </div>

        <div className="cal-body">
          <div className="cal-gutter">
            {hours.map((h) => (
              <div key={h} className="cal-hour-label" style={{ height: HOUR_PX }}>
                {pad(h)}:00
              </div>
            ))}
          </div>

          {days.map((d, i) => {
            const key = dateKey(d);
            const laid = layoutDay(byDay[key] || []);
            return (
              <div key={key} className={`cal-day-col ${key === todayKey ? 'today' : ''}`}>
                {hours.map((h) => <div key={h} className="cal-hour-line" style={{ height: HOUR_PX }} />)}

                {key === todayKey && nowInWeek && nowTop >= 0 && (
                  <div className="cal-now" style={{ top: nowTop }}>
                    <span className="cal-now-dot" style={{ left: 0 }} />
                  </div>
                )}

                {laid.map((l) => {
                  const draft = draftOf(l);
                  const start = draft ? draft.start : new Date(l.scheduled_time);
                  const dur = draft ? draft.dur : l.duration_minutes;
                  const { top, height } = blockGeometry(start, dur);
                  const width = 100 / l.cols;
                  const left = l.col * width;
                  const cancelled = l.status.startsWith('cancelled') || l.status === 'missed_teacher';
                  return (
                    <div key={l.id}
                         className={`cal-block ${drag?.id === l.id ? 'dragging' : ''} ${cancelled ? 'cancelled' : ''}`}
                         style={{ top, height, left: `calc(${left}% + 2px)`, width: `calc(${width}% - 4px)` }}
                         title={`${students[l.student_id] || ''} · ${STATUS_LABELS[l.status] || ''}\n${fmtRange(start, dur)}`}
                         onPointerDown={(e) => startDrag(e, l, 'move')}>
                      <div className="cal-block-title">{students[l.student_id]}</div>
                      <div className="cal-block-time">{fmtRange(start, dur)}</div>
                      <div className="cal-resize" onPointerDown={(e) => startDrag(e, l, 'resize')} />
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>
      </div>
      <p className="muted cal-hint">Перетаскивайте блок, чтобы перенести занятие (шаг 15 минут). Тяните нижний край, чтобы изменить длительность.</p>
    </div>
  );
}
