// Runs inside the Google Meet page (world MAIN), before Meet starts.
// When Meet asks for the camera, Meet receives a copy of the video with the
// Deaf person's message written at the bottom. Every participant sees it,
// without installing anything. The same video frames are used to recognize
// the signs (photos asked by panel.js), so the camera is opened only once.
(() => {
  if (window.__speakableCamera) return;
  window.__speakableCamera = true;

  const FROM_PANEL = 'speakable-panel';
  const TO_PANEL = 'speakable-camera';
  const SNAP_WIDTH = 640;

  let overlay = null;  // picture of the message, drawn by the server
  let live = 0;        // number of camera copies currently running
  let asked = false;   // the panel wants a photo

  function tell(data) {
    window.postMessage({ source: TO_PANEL, ...data }, '*');
  }

  window.addEventListener('message', async ({ source, data }) => {
    if (source !== window || data?.source !== FROM_PANEL) return;
    if (data.type === 'overlay') {
      overlay = await createImageBitmap(new Blob([data.png], { type: 'image/png' }));
    } else if (data.type === 'snap') {
      if (live) asked = true;
      else tell({ type: 'snap', bytes: null });
    } else if (data.type === 'hello') {
      tell({ type: 'camera', on: live > 0 });
    }
  });

  async function sendPhoto(frame) {
    const width = Math.min(SNAP_WIDTH, frame.displayWidth);
    const height = Math.round(frame.displayHeight * (width / frame.displayWidth));
    const canvas = new OffscreenCanvas(width, height);
    canvas.getContext('2d').drawImage(frame, 0, 0, width, height);
    frame.close();
    const blob = await canvas.convertToBlob({ type: 'image/jpeg', quality: 0.9 });
    tell({ type: 'snap', bytes: await blob.arrayBuffer() });
  }

  function withText(track) {
    const processor = new MediaStreamTrackProcessor({ track });
    const generator = new MediaStreamTrackGenerator({ kind: 'video' });
    let canvas = null;
    let context = null;
    let ended = false;
    const finish = () => {
      if (ended) return;
      ended = true;
      live -= 1;
      tell({ type: 'camera', on: live > 0 });
    };
    live += 1;
    tell({ type: 'camera', on: true });

    const transform = new TransformStream({
      transform(frame, controller) {
        const width = frame.displayWidth;
        const height = frame.displayHeight;
        if (asked) {
          asked = false;
          sendPhoto(frame.clone()).catch(() => {});
        }
        if (!canvas || canvas.width !== width || canvas.height !== height) {
          canvas = new OffscreenCanvas(width, height);
          context = canvas.getContext('2d');
        }
        context.drawImage(frame, 0, 0, width, height);
        if (overlay) {
          const band = overlay.height * (width / overlay.width);
          context.drawImage(overlay, 0, height - band, width, band);
        }
        const copy = new VideoFrame(canvas, { timestamp: frame.timestamp });
        frame.close();
        controller.enqueue(copy);
      },
    });
    processor.readable.pipeThrough(transform).pipeTo(generator.writable)
      .catch(() => {}).finally(finish);

    // When Meet stops the copy, the real camera stops too, and the reverse.
    const stopCopy = generator.stop.bind(generator);
    generator.stop = () => { stopCopy(); track.stop(); finish(); };
    track.addEventListener('ended', () => { stopCopy(); finish(); });
    // Meet sometimes changes the camera settings: pass them to the real camera.
    generator.applyConstraints = (constraints) => track.applyConstraints(constraints);
    generator.getSettings = () => track.getSettings();
    generator.getCapabilities = () => track.getCapabilities();
    generator.getConstraints = () => track.getConstraints();
    Object.defineProperty(generator, 'label', { get: () => track.label });
    return generator;
  }

  const original = MediaDevices.prototype.getUserMedia;
  MediaDevices.prototype.getUserMedia = async function (constraints) {
    const stream = await original.call(this, constraints);
    const video = stream.getVideoTracks();
    if (!video.length || typeof MediaStreamTrackProcessor === 'undefined') return stream;
    try {
      const copy = new MediaStream([...stream.getAudioTracks(), ...video.map(withText)]);
      console.info('[SpeakAble] Camera ready: the message is written in the video.');
      return copy;
    } catch (error) {
      console.warn('[SpeakAble] Could not use the camera copy, normal video kept.', error);
      return stream;
    }
  };
})();
