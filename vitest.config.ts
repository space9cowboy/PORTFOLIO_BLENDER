import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    include: ['tests/unitaires/**/*.test.ts'],
    environment: 'node',
    testTimeout: 30000,
  },
});
