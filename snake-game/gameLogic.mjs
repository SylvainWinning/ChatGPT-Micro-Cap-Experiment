export const DIRECTIONS = {
  UP: { x: 0, y: -1 },
  DOWN: { x: 0, y: 1 },
  LEFT: { x: -1, y: 0 },
  RIGHT: { x: 1, y: 0 },
};

export const DIRECTION_KEYS = {
  ArrowUp: 'UP',
  ArrowDown: 'DOWN',
  ArrowLeft: 'LEFT',
  ArrowRight: 'RIGHT',
  w: 'UP',
  W: 'UP',
  s: 'DOWN',
  S: 'DOWN',
  a: 'LEFT',
  A: 'LEFT',
  d: 'RIGHT',
  D: 'RIGHT',
};

function isOppositeDirection(current, next) {
  return current.x + next.x === 0 && current.y + next.y === 0;
}

export function setPendingDirection(state, nextDirection) {
  if (!nextDirection) {
    return;
  }
  if (!isOppositeDirection(state.direction, nextDirection)) {
    state.pendingDirection = nextDirection;
  }
}

export function clampFoodPosition({ cols, rows, snake }, rng) {
  const available = [];
  for (let y = 0; y < rows; y += 1) {
    for (let x = 0; x < cols; x += 1) {
      const occupied = snake.some((segment) => segment.x === x && segment.y === y);
      if (!occupied) {
        available.push({ x, y });
      }
    }
  }

  if (available.length === 0) {
    return null;
  }

  const index = Math.floor(rng() * available.length);
  return available[index];
}

export function createGameState({ cols = 20, rows = 20, rng = Math.random } = {}) {
  const startX = Math.floor(cols / 2);
  const startY = Math.floor(rows / 2);
  const state = {
    cols,
    rows,
    snake: [
      { x: startX, y: startY },
      { x: startX - 1, y: startY },
      { x: startX - 2, y: startY },
    ],
    direction: DIRECTIONS.RIGHT,
    pendingDirection: DIRECTIONS.RIGHT,
    food: { x: startX + 3, y: startY },
    score: 0,
    isGameOver: false,
  };
  const seededFood = clampFoodPosition(state, rng);
  if (seededFood) {
    state.food = seededFood;
  }
  return state;
}

export function step(state, rng = Math.random) {
  if (state.isGameOver) {
    return state;
  }

  state.direction = state.pendingDirection;
  const head = state.snake[0];
  const nextHead = {
    x: head.x + state.direction.x,
    y: head.y + state.direction.y,
  };

  const hitWall =
    nextHead.x < 0 ||
    nextHead.x >= state.cols ||
    nextHead.y < 0 ||
    nextHead.y >= state.rows;
  const hitSelf = state.snake.some(
    (segment) => segment.x === nextHead.x && segment.y === nextHead.y
  );

  if (hitWall || hitSelf) {
    state.isGameOver = true;
    return state;
  }

  const ateFood = nextHead.x === state.food.x && nextHead.y === state.food.y;
  state.snake.unshift(nextHead);

  if (!ateFood) {
    state.snake.pop();
  } else {
    state.score += 1;
    const nextFood = clampFoodPosition(state, rng);
    if (nextFood) {
      state.food = nextFood;
    } else {
      state.isGameOver = true;
    }
  }

  return state;
}

export function resetGame(state, rng = Math.random) {
  return createGameState({ cols: state.cols, rows: state.rows, rng });
}
