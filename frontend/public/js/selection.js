let selectedLessons = new Set();
let isDragging = false;
let selectionBox = null;

function initSelection() {
  const container = document.querySelector('.schedule-table-wrapper');
  if (!container) return;

  let startX, startY;
  let selectionBox = null;
  let isDragging = false;

  container.addEventListener('mousedown', (e) => {
    if (e.target.closest('.action-btn')) return;
    isDragging = true;
    selectionBox = document.createElement('div');
    selectionBox.className = 'selection-box';
    document.body.appendChild(selectionBox);
    startX = e.clientX;
    startY = e.clientY;
  });

  document.addEventListener('mousemove', (e) => {
    if (!isDragging) return;
    updateSelectionBox(startX, startY, e.clientX, e.clientY);
    highlightCardsInBox();
  });

  document.addEventListener('mouseup', () => {
    if (!isDragging) return;
    isDragging = false;
    document.body.removeChild(selectionBox);
    updateMassActionButton();
  });
}

function updateSelectionBox(x1, y1, x2, y2) {
  const left = Math.min(x1, x2);
  const top = Math.min(y1, y2);
  const width = Math.abs(x2 - x1);
  const height = Math.abs(y2 - y1);
  selectionBox.style.left = left + 'px';
  selectionBox.style.top = top + 'px';
  selectionBox.style.width = width + 'px';
  selectionBox.style.height = height + 'px';
}

function highlightCardsInBox() {
  const rect = selectionBox.getBoundingClientRect();
  document.querySelectorAll('.lesson-card').forEach(card => {
    const cardRect = card.getBoundingClientRect();
    if (
      cardRect.left < rect.right &&
      cardRect.right > rect.left &&
      cardRect.top < rect.bottom &&
      cardRect.bottom > rect.top
    ) {
      card.classList.add('selected');
      selectedLessons.add(card.dataset.id);
    } else {
      card.classList.remove('selected');
      selectedLessons.delete(card.dataset.id);
    }
  });
}

function updateMassActionButton() {
  document.getElementById('massActionBtn').disabled = selectedLessons.size === 0;
}