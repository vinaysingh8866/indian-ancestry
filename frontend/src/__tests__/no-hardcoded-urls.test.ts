/**
 * Test that api.ts does not contain hardcoded localhost URLs.
 * All external service calls should go through the Vite proxy.
 */
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'fs';
import { resolve } from 'path';

describe('no hardcoded URLs in api.ts', () => {
  const apiSource = readFileSync(resolve(__dirname, '../lib/api.ts'), 'utf-8');

  it('should not reference localhost:8001 (Python sidecar)', () => {
    expect(apiSource).not.toMatch(/localhost:8001/);
  });

  it('should not reference localhost:3001 (Rust backend)', () => {
    expect(apiSource).not.toMatch(/localhost:3001/);
  });

  it('should not contain SIDECAR_URL constant', () => {
    expect(apiSource).not.toMatch(/SIDECAR_URL/);
  });

  it('upload should use /api/consumer path', () => {
    expect(apiSource).toMatch(/\/consumer\/analyze/);
  });
});
