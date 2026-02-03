import {
  createGameState,
  DIRECTION_KEYS,
  DIRECTIONS,
  setPendingDirection,
  step,
  resetGame,
} from './gameLogic.mjs';

const GRID_SIZE = 20;
const TICK_MS = 150;

const board = document.querySelector('[data-board]');
const scoreValue = document.querySelector('[data-score]');
const statusValue = document.querySelector('[data-status]');
const restartButton = document.querySelector('[data-restart]');
const pauseButton = document.querySelector('[data-pause]');
const controlButtons = document.querySelectorAll('[data-direction]');

const cells = [];
let gameState = createGameState({ cols: GRID_SIZE, rows: GRID_SIZE });
let isPaused = false;
let timerId = null;

function buildGrid() {
  board.style.gridTemplateColumns = `repeat(${GRID_SIZE}, 1fr)`;
  board.style.gridTemplateRows = `repeat(${GRID_SIZE}, 1fr)`;
  board.innerHTML = '';
  cells.length = 0;
  for (let i = 0; i < GRID_SIZE * GRID_SIZE; i += 1) {
    const cell = document.createElement('div');
    cell.className = 'cell';
    cells.push(cell);
    board.appendChild(cell);
  }
}

function cellIndex(position) {
  return position.y * GRID_SIZE + position.x;
}

function clearCells() {
  cells.forEach((cell) => {
    cell.classList.remove('snake', 'head', 'food');
  });
}

function render() {
  clearCells();
  gameState.snake.forEach((segment, index) => {
    const cell = cells[cellIndex(segment)];
    if (cell) {
      cell.classList.add('snake');
      if (index === 0) {
        cell.classList.add('head');
      }
    }
  });

  const foodCell = cells[cellIndex(gameState.food)];
  if (foodCell) {
    foodCell.classList.add('food');
  }

  scoreValue.textContent = `${gameState.score}`;
  statusValue.textContent = gameState.isGameOver
    ? 'Game Over'
    : isPaused
      ? 'Paused'
      : 'Playing';
}

function tick() {
  if (isPaused || gameState.isGameOver) {
    return;
  }
  step(gameState);
  if (gameState.isGameOver) {
    pauseButton.textContent = 'Play';
  }
  render();
}

function startLoop() {
  if (timerId) {
    clearInterval(timerId);
  }
  timerId = setInterval(tick, TICK_MS);
}

function handleDirection(directionKey) {
  const direction = DIRECTIONS[directionKey];
  if (!direction) {
    return;
  }
  setPendingDirection(gameState, direction);
}

function handleKeydown(event) {
  const directionKey = DIRECTION_KEYS[event.key];
  if (directionKey) {
    event.preventDefault();
    handleDirection(directionKey);
  }

  if (event.key === ' ') {
    event.preventDefault();
    togglePause();
  }
}

function togglePause() {
  if (gameState.isGameOver) {
    return;
  }
  isPaused = !isPaused;
  pauseButton.textContent = isPaused ? 'Play' : 'Pause';
  render();
}

function restartGame() {
  gameState = resetGame(gameState);
  isPaused = false;
  pauseButton.textContent = 'Pause';
  render();
}

buildGrid();
render();
startLoop();

window.addEventListener('keydown', handleKeydown);
restartButton.addEventListener('click', restartGame);
pauseButton.addEventListener('click', togglePause);
controlButtons.forEach((button) => {
  button.addEventListener('click', () => handleDirection(button.dataset.direction));
});
