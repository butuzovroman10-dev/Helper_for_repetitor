import { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../api.js';

const HOUR_START = 7;
const HOUR_END = 24;
const HOUR_PX = 60;
const SNAP = 15;
const MIN_DURATION = 30;
const GUTTER = 56;

const pad = (n) => String(n).padStart(2, '0');
const DAY_NAMES = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
const FULL_DAY_NAMES = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье'];

const toMin = (t) => {  // "16:00:00" -> минуты от полуночи
  const [h, m] = t.slice(0, 5).split(':').map(Number);
  return h * 60 + m;
};
const toHHMM = (min) => `${pad(Math.floor(min / 60))}:${pad(min % 60)}`;

const mondayOf = (date) => {
  const d = new Date(date);
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  d.setHours(0, 0, 0, 0);
  return d;
};
const dateKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

/**
 * Недельная сетка окон доступности.
 * Выделение мышью по пустому месту — создаёт окно.
 * Блок можно перетаскивать (в т.ч. между днями), тянуть за нижний край,
 * удалять кнопкой ✕.
 */
export default function Availability() {
  const [weekStart, setWeekStart] = useState(() => mondayOf(new Date()));
  const [windows, setWindows] = useState([]);
  const [error, setError] = useState('');
  const [sel, setSel] = useState(null);
  const bodyRef = useRef(null);
  const dayWidthRef = useRef(100);

  const load = useCallback(async () => {
    try {
      setWindows(await api.get('/api/availability/'));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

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

  const yToMin = (clientY) => {
    const rect = bodyRef.current.querySelector('.cal-body').getBoundingClientRect();
    const raw = ((clientY - rect.top) / HOUR_PX * 60) + HOUR_START * 60;
    return Math.max(HOUR_START * 60, Math.min(HOUR_END * 60, Math.round(raw / SNAP) * SNAP));
  };

  const onBgPointerDown = (e, dayIdx) => {
    if (e.target.closest('.avail-block') || e.button !== 0) return;
    e.preventDefault();
    remeasure();
    const m = yToMin(e.clientY);
    setSel({ mode: 'create', day: dayIdx, anchor: m, startMin: m, endMin: m, startX: e.clientX, startY: e.clientY });
  };

  const onBlockPointerDown = (e, w, mode) => {
    e.preventDefault();
    e.stopPropagation();
    remeasure();
    const startMin = toMin(w.start_time);
    const endMin = toMin(w.end_time);
    setSel({
      mode, id: w.id, day: w.day_of_week,
      anchor: startMin, startMin, endMin,
      startX: e.clientX, startY: e.clientY,
    });
  };

  useEffect(() => {
    if (!sel) return;
    const onMove = (e) => {
      setSel((s) => {
        if (!s) return s;
        if (s.mode === 'create') {
          const m = yToMin(e.clientY);
          return { ...s, startMin: Math.min(s.anchor, m), endMin: Math.max(s.anchor, m) };
        }
        if (s.mode === 'resize') {
          const m = yToMin(e.clientY);
          return { ...s, endMin: Math.max(s.startMin + MIN_DURATION, m) };
        }
        // move: вертикально — минуты, горизонтально — день недели
        const dMin = Math.round(((e.clientY - s.startY) / HOUR_PX * 60) / SNAP) * SNAP;
        const dDay = Math.round((e.clientX - s.startX) / dayWidthRef.current);
        const dur = s.endMin - s.startMin;
        let start = s.anchor + dMin;
        start = Math.max(HOUR_START * 60, Math.min(HOUR_END * 60 - dur, start));
        const day = Math.max(0, Math.min(6, s.day + dDay));
        return { ...s, startMin: start, endMin: start + dur, renderDay: day };
      });
    };
    const onUp = async () => {
      const s = sel;
      setSel(null);
      if (!s) return;
      try {
        if (s.mode === 'create') {
          if (s.endMin - s.startMin < MIN_DURATION) return; // клик, а не выделение
          await api.post('/api/availability/', {
            day_of_week: s.day,
            start_time: toHHMM(s.startMin),
            end_time: toHHMM(s.endMin),
          });
        } else if (s.mode === 'resize') {
          await api.patch(`/api/availability/${s.id}`, { end_time: toHHMM(s.endMin) });
        } else {
          const day = s.renderDay ?? s.day;
          if (day === s.day && s.startMin === s.anchor) return;
          await api.patch(`/api/availability/${s.id}`, {
            day_of_week: day,
            start_time: toHHMM(s.startMin),
            end_time: toHHMM(s.endMin),
          });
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
  }, [sel, load]);

  const remove = async (e, w) => {
    e.stopPropagation();
    try {
      await api.delete(`/api/availability/${w.id}`);
      await load();
    } catch (err) {
      setError(err.message);
    }
  };

  const days = Array.from({ length: 7 }, (_, i) => {
    const d = new Date(weekStart);
    d.setDate(d.getDate() + i);
    return d;
  });
  const hours = Array.from({ length: HOUR_END - HOUR_START }, (_, i) => HOUR_START + i);
  const todayKey = dateKey(new Date());

  const geom = (startMin, endMin) => ({
    top: (startMin - HOUR_START * 60) / 60 * HOUR_PX,
    height: Math.max(20, (endMin - startMin) / 60 * HOUR_PX - 3),
  });

  return (
    <div>
      <div className="page-head">
        <h1>Мои окна</h1>
        <div>
          <button className="btn" onClick={() => setWeekStart(mondayOf(new Date()))}>Сегодня</button>
          <button className="btn" onClick={() => setWeekStart(new Date(weekStart.getTime() - 7 * 86400000))}>‹</button>
          <button className="btn" onClick={() => setWeekStart(new Date(weekStart.getTime() + 7 * 86400000))}>›</button>
        </div>
      </div>
      <p className="muted">
        Зажмите мышь на сетке и выделите область — это создаст окно доступности.
        Блок можно перетаскивать, тянуть за нижний край, удалить кнопкой ✕.
        Окна повторяются каждую неделю.
      </p>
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
              <div key={h} className="cal-hour-label" style={{ height: HOUR_PX }}>{pad(h)}:00</div>
            ))}
          </div>

          {days.map((d, i) => {
            const dayWindows = windows.filter((w) => w.day_of_week === i);
            const isSelHere = sel && (sel.mode === 'create' ? sel.day === i : (sel.renderDay ?? sel.day) === i);
            return (
              <div key={dateKey(d)}
                   className={`cal-day-col avail-col ${dateKey(d) === todayKey ? 'today' : ''}`}
                   onPointerDown={(e) => onBgPointerDown(e, i)}>
                {hours.map((h) => <div key={h} className="cal-hour-line" style={{ height: HOUR_PX }} />)}

                {dayWindows.map((w) => {
                  const isDragged = sel && sel.id === w.id;
                  const startMin = isDragged ? sel.startMin : toMin(w.start_time);
                  const endMin = isDragged ? sel.endMin : toMin(w.end_time);
                  const { top, height } = geom(startMin, endMin);
                  return (
                    <div key={w.id}
                         className={`avail-block ${isDragged ? 'dragging' : ''}`}
                         style={{ top, height }}
                         title={`${FULL_DAY_NAMES[w.day_of_week]}, ${toHHMM(startMin)}–${toHHMM(endMin)}`}
                         onPointerDown={(e) => onBlockPointerDown(e, w, 'move')}>
                      <span className="avail-block-time">{toHHMM(startMin)}–{toHHMM(endMin)}</span>
                      <button className="avail-del" title="Удалить окно"
                              onPointerDown={(e) => e.stopPropagation()}
                              onClick={(e) => remove(e, w)}>✕</button>
                      <div className="cal-resize" onPointerDown={(e) => onBlockPointerDown(e, w, 'resize')} />
                    </div>
                  );
                })}

                {isSelHere && sel.mode === 'create' && sel.endMin > sel.startMin && (
                  <div className="avail-select"
                       style={geom(sel.startMin, sel.endMin)} />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {windows.length > 0 && (
        <p className="muted cal-hint">
          {FULL_DAY_NAMES.map((name, i) => {
            const ws = windows.filter((w) => w.day_of_week === i)
              .sort((a, b) => toMin(a.start_time) - toMin(b.start_time));
            if (!ws.length) return null;
            return <span key={i} style={{ marginRight: 16 }}>
              <b>{name}:</b> {ws.map((w) => `${toHHMM(toMin(w.start_time))}–${toHHMM(toMin(w.end_time))}`).join(', ')}
            </span>;
          })}
        </p>
      )}
    </div>
  );
}
