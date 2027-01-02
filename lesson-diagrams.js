// The complete set of examples is readable without a script or a network request.
for (const diagram of document.querySelectorAll('.tf-diagram')) {
  const buttons = [...diagram.querySelectorAll('.dv-switch button')];
  const scenes = [...diagram.querySelectorAll('.dv-scene')];
  if (!buttons.length || scenes.length !== buttons.length) continue;
  function show(index) {
    scenes.forEach((scene, i) => {
      scene.hidden = i !== index;
      buttons[i].setAttribute('aria-pressed', String(i === index));
    });
  }
  buttons.forEach((button, index) => {
    button.addEventListener('click', () => show(index));
    button.addEventListener('keydown', event => {
      const keys = { ArrowRight: index + 1, ArrowLeft: index - 1, Home: 0, End: buttons.length - 1 };
      if (!Object.hasOwn(keys, event.key)) return;
      event.preventDefault();
      const next = (keys[event.key] + buttons.length) % buttons.length;
      buttons[next].focus();
      show(next);
    });
  });
  show(0);
  diagram.classList.add('dv-ready');
}
