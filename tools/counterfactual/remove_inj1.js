// Run B: guard.js, then remove intervention inj-1 when the game publishes window.__datarun (before frame 0).
// Paste guard.js first, then this.
(() => {
  let held;
  Object.defineProperty(window, '__datarun', {
    configurable: true,
    get() { return held; },
    set(v) {
      held = v;
      try {
        const before = v.scenario.challenges.map(c => c.id);
        v.scenario.challenges = v.scenario.challenges.filter(c => c.id !== 'inj-1');
        window.__removed = { before, after: v.scenario.challenges.map(c => c.id), frameAtRemoval: v.frame };
      } catch (e) {
        window.__removed = { error: String(e) };
      }
    },
  });
  return 'ok';
})();
// After the round: window.__removed should show inj-1 in `before` only and frameAtRemoval 0.
