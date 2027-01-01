// Filming a LIVE web app/game frame-perfectly (optional footage for the film). Run from your work folder:
//   node path/to/shot.example.mjs            (game served at GAME_URL)
import { openPage, record, hideUI, stepFrames, withLock } from '../scripts/capture.mjs';

const GAME = process.env.GAME_URL || 'http://localhost:8767/examples/live-app-demo/index.html';

await withLock('trailer', async () => {
  const { browser, page } = await openPage(GAME);
  // 1) wait until the game is ready; drive it through its own debug hooks
  await page.waitForFunction(() => window.game && window.game.ready, null, { timeout: 60000 });
  await hideUI(page, ['#hud']);

  // 2) golden-hour push-in: time of day fixed, camera eases in over 6 s
  await page.evaluate(() => game.setTime(19.6));
  await record(page, 'city_sunset', 180, ({ t }) => {
    const k = Math.min(1, t / 6), e = k * k * (3 - 2 * k);
    game.camera.zoom = 1 + 0.25 * e;
    game.camera.x = -120 + 240 * e;
  }, { warm: 10 });

  // 3) time-lapse: the city grows — 6 game frames per recorded frame
  await page.evaluate(() => { game.reset(); game.setTime(11); game.camera.zoom = 1; game.camera.x = 0; });
  await record(page, 'city_grow', 150, () => { window.__cap.step(5); }, { warm: 2 });

  // 4) night: jump an hour of game time instantly, then film
  await page.evaluate(() => game.setTime(22.5));
  await stepFrames(page, 30);
  await record(page, 'city_night', 150, ({ t }) => { game.camera.x = 200 - t * 30; }, { warm: 10 });

  await browser.close();
});
