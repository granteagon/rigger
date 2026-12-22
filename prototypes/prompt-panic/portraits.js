'use strict';

// The cabinet's clock mascot and the players share the same inky outlines.
function portrait(id) {
  const ink = '#102e33';
  const cream = '#fff4d5';
  const face = (skin, expression = 'grin') => `
    <path fill="${skin}" d="M23 44C20 8 78 7 75 44c12-4 12 15-1 15C68 82 32 82 24 59 11 59 10 40 23 44Z"/>
    <g fill="${ink}" stroke="none">
      <ellipse cx="39" cy="48" rx="3.7" ry="6.5"/>
      ${expression === 'wink' ? '<path d="M55 51q5-14 12-2l-2 2q-5-4-10 0Z"/>' : '<ellipse cx="61" cy="48" rx="3.7" ry="6.5"/>'}
      <circle cx="40" cy="45" r="1.3" fill="white"/>
      ${expression === 'wink' ? '' : '<circle cx="62" cy="45" r="1.3" fill="white"/>'}
      <path d="M47 56l4-5 2 6Z" opacity=".32"/>
      <path d="M28 55h7m30 0h5" stroke="#ef6650" stroke-width="4" opacity=".6"/>
    </g>
    ${expression === 'smile' ? '<path d="M43 62q7 6 15-1" stroke-width="3"/>' : '<path d="M41 61q9 15 19-1Z" fill="white" stroke-width="2.6"/>'}`;
  const glasses = `<g stroke-width="3">
    <circle cx="38" cy="48" r="10.5"/><circle cx="62" cy="48" r="10.5"/>
    <path d="M27 46l-7-2m29 3h2m22-1 6-2"/></g>`;
  const shoulders = (shirt) => `
    <path fill="${shirt}" d="M10 105c1-23 16-34 39-34s38 11 40 34q-40 9-79 0Z"/>`;
  const grip = (skin) => `
    <path fill="${skin}" d="M83 93c-7-6-1-15 3-12l4 3c8-9 16 4 8 13-5 6-13 5-15-4Z"/>
    <path d="M90 84l-3 4" stroke-width="2.5"/>`;

  let player;
  switch (id) {
    case 'social':
      player = `
        <path fill="#613650" d="M23 28C3 26 5 9 17 10c8-14 32-4 25 13l-7 10Z"/>
        <path d="M15 17q3-5 8-4" stroke="#c17b86"/>
        <path d="M22 28q4-9 15-10l2 8-12 8Z" fill="#ffcb65"/>
        ${shoulders('#ff7956')}
        <path d="M32 74l16 28 16-28" fill="${cream}"/>
        <path d="M33 74l-9 10 10 2-3 7 17 10m16-29 8 10-9 2 3 7-18 10" fill="#ffaf70"/>
        ${face('#c8784d', 'wink')}
        <path fill="#613650" d="M21 46C7 22 34 11 53 15q30 2 24 30l-6 3-4-16q-17 10-35 3l-5 14Z"/>
        <path d="M29 27q9-8 23-6" stroke="#c17b86"/>
        <path d="M18 56c-11 10 8 16 5 3m55-3c10 12-8 15-5 3" fill="#ffcc62" stroke-width="3"/>
        <g transform="rotate(12 91 70)">
          <rect x="79" y="48" width="25" height="43" rx="6" fill="#73d2c3"/>
          <circle cx="86" cy="55" r="2.5" fill="${ink}" stroke="none"/>
          <path d="M91 78c-18-12-3-18 0-11 5-8 17-1 0 11Z" fill="#fc6e53" stroke-width="2"/>
        </g>
        ${grip('#c8784d')}
        <path d="M93 15l3 9 9 3-9 3-3 9-3-9-9-3 9-3Z" fill="#ffcb65" stroke-width="2.6"/>`;
      break;
    case 'developer':
      player = `
        ${shoulders('#a59ce5')}
        <path d="M25 92Q4 62 35 70l14 12 15-12q29-6 11 22" fill="#d3c5fd"/>
        ${face('#ffbc86', 'smile')}
        <path fill="#284853" d="M23 46Q8 31 22 23l-1-6 15 1-2-9q5-3 17 2c20-12 35 8 25 33l-5-5-5-14Q52 38 31 33l-4 12Z"/>
        <path d="M37 25q8 2 20-5" stroke="#5c7c85"/>
        ${glasses}
        <path d="M15 47C7-6 91-6 83 47" stroke-width="8"/>
        <path d="M15 47C7-6 91-6 83 47" stroke="#62c3b2" stroke-width="3"/>
        <rect x="9" y="38" width="13" height="24" rx="6" fill="#62c3b2"/>
        <rect x="77" y="38" width="13" height="24" rx="6" fill="#62c3b2"/>
        <path d="M48 101l-4-20q-1-5 5-5h51q5 0 4 5l-5 20" fill="#246266"/>
        <path d="M66 84l-6 5 6 5m14-10 6 5-6 5m-5-12-4 14" stroke="#dbf475" stroke-width="3"/>
        <path d="M33 101h72l-5 7H39Z" fill="#a0d8cd"/>`;
      break;
    case 'founder':
      player = `
        <path d="M20 35C18 1 73-3 78 32q0 32 14 32-5 17-39 14Q12 85 5 66q12-2 15-31Z" fill="#d95632"/>
        ${shoulders('#257d80')}
        <path d="M31 74l18 30 16-30" fill="#ffcc62"/>
        <path d="M31 74l-9 9 10 2-3 8 20 11-10-29m25-1 10 9-10 2 3 8-18 11 9-29" fill="${cream}"/>
        ${face('#ffd09d')}
        <path d="M22 49C6 27 28 0 52 10c26-4 34 23 23 38l-5-9q-10-4-16-15-7 13-29 15Z" fill="#ff7749"/>
        <path d="M27 28q6-11 16-11" stroke="#ffbd72"/>
        <circle cx="20" cy="59" r="4" fill="${cream}"/>
        <circle cx="78" cy="59" r="4" fill="${cream}"/>
        <g transform="rotate(-9 84 84)">
          <rect x="62" y="67" width="43" height="34" rx="3" fill="#ffc565"/>
          <path d="M76 67h13v12l-6-3-7 3Z" fill="${cream}" stroke-width="2.5"/>
          <path d="M68 86h12v9H68Z" stroke="none" fill="${cream}"/>
          <path d="M71 90h6" stroke-width="2"/>
        </g>
        ${grip('#ffd09d')}`;
      break;
    case 'farmer':
      player = `
        ${shoulders('#d8ed76')}
        <path d="M25 78l7-4 5 13h23l5-13 8 4-4 12 3 17q-25 5-49 0l5-17Z" fill="#407992"/>
        <path d="M34 93h1m27 0h1" stroke="#ffca62" stroke-width="5"/>
        ${face('#e7995d')}
        <path d="M50 58q-6-6-14 1l-7 4q9 8 21 0 12 8 21 0l-7-4q-8-7-14-1Z" fill="#713f32" stroke-width="2.5"/>
        <g transform="rotate(-5 49 32)">
          <path d="M19 32 27 8q3-5 12-2l12 4 13-3q5-1 7 6l6 19Z" fill="#ffce65"/>
          <path d="M22 23q31 4 52 0l2 9H19Z" fill="#f67c43"/>
          <path d="M6 32q43 3 85 0c3 13-25 4-41 5S5 45 6 32Z" fill="#ffde8a"/>
        </g>
        <g transform="rotate(14 92 74)">
          <path d="M89 66c-16-11-14-23-3-14q-1-24 9-9l-1 10c14-13 12 6 1 13Z" fill="#9fce54"/>
          <path d="M80 69q9-12 23-2-1 17-14 35-8-12-9-33Z" fill="#ff8349"/>
          <path d="M81 73h7m7 6h5" stroke-width="2.4"/>
        </g>
        ${grip('#e7995d')}`;
      break;
    case 'printer':
      player = `
        ${shoulders('#ffd16a')}
        <path d="M25 77l9-3 3 15h24l3-15 9 4-3 28q-21 6-43 1Z" fill="#2b737a"/>
        <path d="M34 97h23v10H34Z" fill="#75c5b5"/>
        ${face('#a95938')}
        <path d="M20 42Q8 32 19 26q-2-13 11-11c8-17 20-7 24-5 11-8 20-2 19 7 13-2 14 12 7 16q4 7-6 12l-6-12q-18 4-39-2l-3 14Z" fill="#442d3b"/>
        <path d="M13 34C9-5 75-6 79 30l-7 6q-23-10-59-2Z" fill="#5ec8bf"/>
        <path d="M49 28Q47 10 61 11" stroke="#287578" stroke-width="3"/>
        <path d="M24 25q19-5 41 2l13 10q-20-4-44 0L6 39q-6-9 18-14Z" fill="#f7788b"/>
        <path d="M68 39q8 6 10-1" stroke-width="2.5"/>
        <g stroke-width="3">
          <path d="M82 97 64 64l11-7 16 36Z" fill="#57cbde"/>
          <path d="M78 97 76 54h15l-1 43Z" fill="#ff7f98"/>
          <path d="M78 95l18-39 13 7-20 38Z" fill="#ffdc55"/>
          <path d="M69 73l10-7m3-3h13m2 2 12 6" stroke="${cream}"/>
        </g>
        ${grip('#a95938')}`;
      break;
    case 'teacher':
      player = `
        <g transform="translate(-5)">
        <path d="M19 52C3 53 2 38 12 35 2 24 9 13 23 16 24 3 36 2 42 9q9-13 19 0 16-6 17 8 15 1 9 15 9 9-3 17l-8 9Z" fill="#fff9e7"/>
        ${shoulders('#fff9e7')}
        <path d="M35 74l14 32 14-32" fill="#68c8be"/>
        <path d="M31 75l-7 9 9 3-2 7 14 11m20-30 7 9-8 3 2 7-13 11"/>
        <path d="M49 80 38 75v12l11-5 10 5V75Z" fill="#ff7651" stroke-width="2.5"/>
        ${face('#c47c55', 'smile')}
        <path d="M21 44q-8-16 5-19 0-10 13-8 10-10 20 0 15-5 14 8 10 6 2 19l-7-12q-7 3-14-5-8 10-22 5l-6 12Z" fill="#fff9e7"/>
        ${glasses}
        </g>
        <path d="M66 101h41m-5-1V32H83" stroke-width="5"/>
        <path d="M92 33 79 66" stroke-width="2.6"/>
        <circle cx="78" cy="68" r="8" fill="#ff8153"/>
        <path d="M85 78q8-1 11-7" stroke-width="2.5"/>
        <path d="M92 69h5v5" stroke-width="2.5"/>
        ${grip('#c47c55')}`;
      break;
    default:
      return '';
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 112 112" aria-hidden="true" focusable="false" fill="none" stroke="${ink}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">${player}</svg>`;
}
