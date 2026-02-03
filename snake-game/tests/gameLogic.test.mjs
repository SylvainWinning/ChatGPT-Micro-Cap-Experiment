import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import {
  createGameState,
  DIRECTIONS,
  setPendingDirection,
  step,
  clampFoodPosition,
} from '../gameLogic.mjs';

const fixedRng = () => 0;

describe('snake game logic', () => {
  it('moves the snake forward each tick', () => {
    const state = createGameState({ cols: 10, rows: 10, rng: fixedRng });
    const headBefore = { ...state.snake[0] };

    step(state, fixedRng);

    assert.equal(state.snake[0].x, headBefore.x + 1);
    assert.equal(state.snake[0].y, headBefore.y);
  });

  it('prevents reversing direction', () => {
    const state = createGameState({ cols: 10, rows: 10, rng: fixedRng });
    setPendingDirection(state, DIRECTIONS.LEFT);
    step(state, fixedRng);

    assert.equal(state.snake[0].x, Math.floor(state.cols / 2) + 1);
  });

  it('grows and scores when eating food', () => {
    const state = createGameState({ cols: 10, rows: 10, rng: fixedRng });
    state.food = { x: state.snake[0].x + 1, y: state.snake[0].y };

    step(state, fixedRng);

    assert.equal(state.score, 1);
    assert.equal(state.snake.length, 4);
  });

  it('ends the game on wall collision', () => {
    const state = createGameState({ cols: 4, rows: 4, rng: fixedRng });
    state.snake = [{ x: 3, y: 2 }];

    step(state, fixedRng);

    assert.equal(state.isGameOver, true);
  });

  it('places food in an empty cell', () => {
    const state = createGameState({ cols: 3, rows: 3, rng: fixedRng });
    state.snake = [
      { x: 0, y: 0 },
      { x: 1, y: 0 },
      { x: 2, y: 0 },
      { x: 0, y: 1 },
      { x: 1, y: 1 },
      { x: 2, y: 1 },
      { x: 0, y: 2 },
    ];

    const food = clampFoodPosition(state, fixedRng);

    assert.deepEqual(food, { x: 1, y: 2 });
  });
});
