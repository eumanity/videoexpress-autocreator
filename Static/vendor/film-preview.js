import * as THREE from './three.module.js';

function hash(value) {
    let result = 2166136261;
    for (const char of String(value)) result = Math.imul(result ^ char.charCodeAt(0), 16777619);
    return result >>> 0;
}

function includesAny(text, words) {
    return words.some(word => text.includes(word));
}

const STYLE_PRESETS = {
    papercraft: {
        label: 'Papercraft',
        saturation: 1,
        lightness: 0,
        ambient: 1.45,
        ambientSky: '#d9e3ff',
        ambientGround: '#57463e',
        key: '#ffd18a',
        keyIntensity: 3.1,
        exposure: 1.12,
        outlines: true,
        backgrounds: {
            forest: '#21372f', rooftop: '#24283f', interior: '#382e37',
            city: '#20263b', landscape: '#263447',
        },
    },
    noir: {
        label: 'Film noir',
        saturation: 0,
        lightness: -0.12,
        ambient: 0.78,
        ambientSky: '#aeb6c4',
        ambientGround: '#24242a',
        key: '#f0f1f5',
        keyIntensity: 4.1,
        exposure: 0.94,
        outlines: false,
        backgrounds: {
            forest: '#111714', rooftop: '#12131a', interior: '#171719',
            city: '#12141a', landscape: '#17191d',
        },
    },
    neon: {
        label: 'Neon night',
        saturation: 1.25,
        lightness: -0.08,
        ambient: 0.82,
        ambientSky: '#9e9cff',
        ambientGround: '#181226',
        key: '#ff63d8',
        keyIntensity: 2.8,
        exposure: 1.2,
        outlines: false,
        backgrounds: {
            forest: '#101c24', rooftop: '#17102c', interior: '#1c1230',
            city: '#100e24', landscape: '#10192a',
        },
    },
    storybook: {
        label: 'Storybook',
        saturation: 0.72,
        lightness: 0.12,
        ambient: 1.85,
        ambientSky: '#fff0d9',
        ambientGround: '#80705b',
        key: '#ffd39a',
        keyIntensity: 2.35,
        exposure: 1.16,
        outlines: false,
        backgrounds: {
            forest: '#738875', rooftop: '#8295aa', interior: '#b28e78',
            city: '#8295aa', landscape: '#89a5a0',
        },
    },
    clay: {
        label: 'Matte miniature',
        saturation: 0.82,
        lightness: 0.06,
        ambient: 1.55,
        ambientSky: '#ffe2bd',
        ambientGround: '#655044',
        key: '#ffc486',
        keyIntensity: 2.55,
        exposure: 1.08,
        outlines: false,
        backgrounds: {
            forest: '#4f6650', rooftop: '#62545b', interior: '#795b4b',
            city: '#4d5260', landscape: '#78846b',
        },
    },
};

export function describeScene(scene = {}, characters = []) {
    const location = String(scene.location || '').toLowerCase();
    const text = `${location} ${scene.action || ''} ${scene.dialogue || ''}`.toLowerCase();
    const shot = String(scene.camera || '').toLowerCase();
    const lighting = String(scene.lighting || '').toLowerCase();
    const setType = includesAny(location, ['forest', 'woods', 'jungle', 'park', 'grove'])
        ? 'forest'
        : includesAny(location, ['roof', 'rooftop'])
            ? 'rooftop'
            : includesAny(location, ['room', 'house', 'interior', 'office', 'hall', 'bedroom', 'kitchen'])
                ? 'interior'
                : includesAny(location, ['city', 'street', 'urban', 'alley', 'station', 'platform', 'harbor'])
                    ? 'city' : 'landscape';
    const cameraShot = includesAny(shot, ['extreme close', 'close-up', 'close up', 'insert'])
        ? 'close' : includesAny(shot, ['wide', 'establishing', 'aerial'])
            ? 'wide' : includesAny(shot, ['low angle', 'ground-level', 'ground level'])
                ? 'low' : includesAny(shot, ['high angle', 'overhead', 'bird'])
                    ? 'high' : 'medium';
    const cameraMotion = includesAny(shot, ['orbit', 'arc']) ? 'orbit'
        : includesAny(shot, ['pan', 'truck', 'track']) ? 'pan'
            : includesAny(shot, ['crane', 'rise', 'tilt up']) ? 'crane'
                : includesAny(shot, ['push', 'dolly', 'zoom']) ? 'push' : 'static';
    const lightColor = includesAny(lighting, ['blue', 'cool', 'moon', 'night'])
        ? '#a7c7ff' : includesAny(lighting, ['red', 'fire', 'crimson'])
            ? '#ff9276' : includesAny(lighting, ['green', 'forest'])
                ? '#c1e49b' : '#ffd18a';
    const lightDirection = lighting.includes('left') ? 'left'
        : lighting.includes('back') || lighting.includes('rim') ? 'back'
            : lighting.includes('right') ? 'right' : 'front';
    const propKinds = [];
    for (const [kind, words] of [
        ['door', ['door', 'gate', 'entrance']],
        ['phone', ['phone', 'telephone', 'mobile', 'ring']],
        ['key', ['key', 'lock', 'unlock']],
        ['lantern', ['lantern', 'lamp', 'candle']],
        ['paper', ['letter', 'note', 'envelope', 'book', 'paper', 'map']],
        ['table', ['table', 'desk', 'counter', 'room', 'office']],
    ]) if (includesAny(text, words)) propKinds.push(kind);
    const namedCharacters = Array.isArray(scene.characters) ? scene.characters : [];
    const chosen = namedCharacters
        .map(name => characters.find(character => character.name === name))
        .filter(Boolean).slice(0, 4);
    const people = chosen.length ? chosen : [{ name: 'Protagonist', description: '' }];
    return {
        setType, cameraShot, cameraMotion, lightColor, lightDirection, propKinds,
        people: people.map(person => ({
            name: String(person.name || 'Character'),
            description: String(person.description || ''),
        })),
    };
}

function makeMaterial(color, extra = {}) {
    return new THREE.MeshStandardMaterial({ color, roughness: 0.88, flatShading: true, ...extra });
}

export function createFilmPreview(canvas) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#20263b');
    const camera = new THREE.PerspectiveCamera(42, 16 / 9, 0.1, 160);
    const ambient = new THREE.HemisphereLight('#d9e3ff', '#57463e', 1.45);
    scene.add(ambient);
    const keyLight = new THREE.DirectionalLight('#ffd18a', 3.1);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.left = -14;
    keyLight.shadow.camera.right = 14;
    keyLight.shadow.camera.top = 14;
    keyLight.shadow.camera.bottom = -8;
    scene.add(keyLight);
    scene.add(keyLight.target);

    const stage = new THREE.Group();
    scene.add(stage);
    const figures = [];
    const orbit = { yaw: 0, pitch: 0.12, wheel: 1, distance: 1, light: 0.85 };
    let descriptor = describeScene();
    let visualStyle = 'papercraft';
    let source = {};
    let sourceCharacters = [];
    let cacheKey = '';
    let disposed = false;
    let dragging = false;
    let lastPointer = { x: 0, y: 0 };

    function addObject(object, parent = stage) {
        object.castShadow = true;
        object.receiveShadow = true;
        parent.add(object);
        return object;
    }

    function addBox(width, height, depth, color, x, y, z, outline = true) {
        const geometry = new THREE.BoxGeometry(width, height, depth);
        const material = makeMaterial(color);
        const object = new THREE.Mesh(geometry, material);
        object.position.set(x, y, z);
        addObject(object);
        if (outline && STYLE_PRESETS[visualStyle].outlines) {
            const edges = new THREE.LineSegments(
                new THREE.EdgesGeometry(geometry),
                new THREE.LineBasicMaterial({ color: new THREE.Color(color).multiplyScalar(0.48) }),
            );
            edges.position.copy(object.position);
            stage.add(edges);
        }
        return object;
    }

    function addTree(x, z, scale, hue) {
        const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.27, 1.7, 5), makeMaterial('#73543f'));
        trunk.position.set(x, 0.84 * scale, z);
        trunk.scale.setScalar(scale);
        addObject(trunk);
        for (let layer = 0; layer < 3; layer++) {
            const leaves = new THREE.Mesh(new THREE.ConeGeometry(1.3 - layer * 0.2, 2.2, 5),
                makeMaterial(hue[layer % hue.length]));
            leaves.position.set(x, (2.1 + layer * 0.82) * scale, z);
            leaves.scale.setScalar(scale);
            leaves.rotation.y = Math.PI / 4;
            addObject(leaves);
        }
    }

    function makeCharacter(person, index) {
        const seed = hash(person.name + person.description);
        const look = person.description.toLowerCase();
        const clothes = includesAny(look, ['yellow', 'gold', 'ochre']) ? '#d7aa4e'
            : includesAny(look, ['red', 'crimson']) ? '#a44e4b'
                : includesAny(look, ['green', 'olive']) ? '#657c5d'
                    : ['#485774', '#704e56', '#4d6962', '#716149'][seed % 4];
        const skin = includesAny(look, ['dark skin', 'deep brown', 'black skin']) ? '#744a39'
            : includesAny(look, ['pale', 'fair skin']) ? '#e1bda3' : '#b98468';
        const figure = new THREE.Group();
        figure.position.set((index - (descriptor.people.length - 1) / 2) * 1.75, 0, 1.1 + index * 0.08);
        stage.add(figure);
        figures.push(figure);
        const body = new THREE.Mesh(new THREE.BoxGeometry(0.76, 1.05, 0.42), makeMaterial(clothes));
        body.position.y = 1.32;
        addObject(body, figure);
        const collar = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.34, 4), makeMaterial('#e4d7bf'));
        collar.position.set(0, 1.8, 0.02);
        collar.rotation.x = Math.PI;
        addObject(collar, figure);
        const head = new THREE.Mesh(new THREE.SphereGeometry(0.34, 12, 8), makeMaterial(skin));
        head.position.y = 2.17;
        addObject(head, figure);
        const hairColor = includesAny(look, ['silver hair', 'white hair']) ? '#c9c4b8'
            : includesAny(look, ['blonde', 'fair hair']) ? '#b49556' : '#302923';
        const hair = new THREE.Mesh(new THREE.SphereGeometry(0.35, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2),
            makeMaterial(hairColor));
        hair.position.set(0, 2.22, -0.015);
        addObject(hair, figure);
        for (const side of [-1, 1]) {
            const eye = new THREE.Mesh(new THREE.SphereGeometry(0.035, 6, 5), makeMaterial('#211d1a'));
            eye.position.set(side * 0.105, 2.18, 0.306);
            addObject(eye, figure);
            const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.15, 0.88, 5), makeMaterial(clothes));
            arm.position.set(side * 0.48, 1.28, 0.02);
            arm.rotation.z = side * -0.13;
            addObject(arm, figure);
            const leg = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.84, 0.28), makeMaterial('#282c37'));
            leg.position.set(side * 0.2, 0.44, 0);
            addObject(leg, figure);
        }
    }

    function makeSet() {
        const seed = hash(source.location || source.title || 'set');
        const floorColor = descriptor.setType === 'forest' ? '#536247'
            : descriptor.setType === 'interior' ? '#665a54' : '#383949';
        addBox(42, 0.18, 36, floorColor, 0, -0.12, -3, false);

        if (descriptor.setType === 'interior') {
            addBox(22, 8.5, 0.24, '#765e58', 0, 4.12, -7, true);
            addBox(0.24, 8.5, 16, '#594d50', -11, 4.12, 1, true);
            addBox(0.24, 8.5, 16, '#665453', 11, 4.12, 1, true);
            addBox(22, 0.22, 16, '#8a7561', 0, 8.38, 1, false);
            addBox(3.1, 2.9, 0.12, '#32465b', 4.4, 4.7, -6.82, true);
            for (const edge of [-1, 1]) addBox(0.16, 3.2, 0.2, '#c69a62', 4.4 + edge * 1.65, 4.7, -6.68, true);
            addBox(3.3, 0.14, 0.18, '#c69a62', 4.4, 6.26, -6.68, true);
            addBox(0.12, 3, 0.2, '#c69a62', 4.4, 4.7, -6.66, true);
        } else if (descriptor.setType === 'forest') {
            addBox(46, 15, 0.3, '#37444b', 0, 7.5, -12, false);
            const foliage = ['#435c50', '#536c56', '#637354'];
            for (let i = 0; i < 13; i++) addTree(-12 + i * 2, -8 - (i % 3) * 2, 0.85 + (i % 4) * 0.12, foliage);
        } else {
            addBox(46, 14, 0.25, descriptor.setType === 'rooftop' ? '#535161' : '#34394c', 0, 7, -14, false);
            for (let i = 0; i < 12; i++) {
                const x = -14 + i * 2.55;
                const height = 3.2 + ((seed >>> (i % 24)) % 5);
                const buildingColor = ['#3d4658', '#50505d', '#474451', '#374452'][i % 4];
                addBox(1.9, height, 1.3, buildingColor, x, height / 2, -9 - (i % 3) * 1.2, false);
                for (let row = 0; row < Math.floor(height / 1.4); row++) {
                    for (let col = 0; col < 2; col++) {
                        const window = new THREE.Mesh(new THREE.PlaneGeometry(0.22, 0.34),
                            makeMaterial((i + row + col) % 4 ? '#c7a875' : '#57677a', { emissive: '#6f5434', emissiveIntensity: 0.13 }));
                        window.position.set(x - 0.48 + col * 0.62, 1 + row * 1.25, -8.32 - (i % 3) * 1.2);
                        addObject(window);
                    }
                }
            }
            if (descriptor.setType === 'rooftop') {
                addBox(24, 1.1, 0.35, '#77717a', 0, 0.48, -5.8, true);
                addBox(0.35, 1.1, 11, '#6d6874', -11.8, 0.48, -0.4, true);
            }
        }
    }

    function makeProps() {
        const props = descriptor.propKinds;
        if (props.includes('table')) {
            addBox(2.4, 0.18, 1.35, '#855f48', 2.6, 1.1, 0, true);
            for (const x of [1.65, 3.55]) for (const z of [-0.48, 0.48])
                addBox(0.14, 1.05, 0.14, '#59463b', x, 0.54, z, false);
        }
        if (props.includes('door')) {
            addBox(2.3, 4.2, 0.22, '#9b765b', -4.4, 2.1, -2.7, true);
            const knob = new THREE.Mesh(new THREE.SphereGeometry(0.11, 8, 6), makeMaterial('#d7b26a', { metalness: 0.5 }));
            knob.position.set(-3.7, 1.95, -2.53);
            addObject(knob);
        }
        if (props.includes('phone')) {
            const phone = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.08, 0.68), makeMaterial('#242a35', { metalness: 0.3 }));
            phone.position.set(2.5, 1.25, 0.1);
            phone.rotation.y = -0.28;
            addObject(phone);
            const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.29, 0.52), makeMaterial('#91b5c5', { emissive: '#45697d', emissiveIntensity: 0.3 }));
            screen.position.set(2.5, 1.296, 0.1);
            screen.rotation.x = -Math.PI / 2;
            addObject(screen);
        }
        if (props.includes('key')) {
            const ring = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.055, 7, 14), makeMaterial('#e0b254', { metalness: 0.5 }));
            ring.position.set(2.4, 1.34, 0.18);
            ring.rotation.x = Math.PI / 2;
            addObject(ring);
            addBox(0.58, 0.09, 0.09, '#e0b254', 2.76, 1.34, 0.18, false);
        }
        if (props.includes('paper')) {
            const paper = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.06, 0.58), makeMaterial('#e6d6b3'));
            paper.position.set(2.25, 1.25, -0.15);
            paper.rotation.y = 0.14;
            addObject(paper);
            for (let i = 0; i < 3; i++) addBox(0.52, 0.012, 0.025, '#9a8871', 2.24, 1.29, -0.3 + i * 0.12, false);
        }
        if (props.includes('lantern')) {
            const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.46, 0.76, 6),
                makeMaterial('#c08a4e', { emissive: '#c27b3a', emissiveIntensity: 0.24 }));
            lamp.position.set(-2.8, 1.2, 0.15);
            addObject(lamp);
            const glow = new THREE.PointLight('#ffc777', 5.2, 13);
            glow.position.set(-2.8, 1.8, 0.15);
            stage.add(glow);
        }
    }

    function rebuild(nextScene, characters) {
        source = nextScene || {};
        sourceCharacters = characters || [];
        descriptor = describeScene(source, characters || []);
        const newKey = JSON.stringify([source, characters, visualStyle]);
        if (newKey === cacheKey) return;
        cacheKey = newKey;
        while (stage.children.length) {
            const object = stage.children.pop();
            object.traverse?.(child => {
                child.geometry?.dispose();
                if (Array.isArray(child.material)) child.material.forEach(material => material.dispose());
                else child.material?.dispose();
            });
        }
        figures.length = 0;
        makeSet();
        makeProps();
        descriptor.people.forEach(makeCharacter);
        applyStyle();
    }

    function applyStyle() {
        const style = STYLE_PRESETS[visualStyle];
        scene.background.set(style.backgrounds[descriptor.setType]);
        ambient.color.set(style.ambientSky);
        ambient.groundColor.set(style.ambientGround);
        ambient.intensity = style.ambient;
        keyLight.color.set(style.key);
        renderer.toneMappingExposure = style.exposure;
        stage.traverse(object => {
            if (object.isLineSegments) {
                object.visible = style.outlines;
                return;
            }
            const materials = Array.isArray(object.material) ? object.material : [object.material];
            for (const material of materials) {
                if (!material?.color) continue;
                const hsl = {};
                material.color.getHSL(hsl);
                material.color.setHSL(
                    hsl.h,
                    hsl.s * style.saturation,
                    Math.max(0, Math.min(1, hsl.l + style.lightness)),
                );
                if ('roughness' in material) material.roughness = visualStyle === 'clay' ? 1 : 0.88;
                if ('flatShading' in material) {
                    material.flatShading = visualStyle !== 'clay';
                    material.needsUpdate = true;
                }
                if (visualStyle === 'neon' && material.emissive) {
                    material.emissive.copy(material.color);
                    material.emissiveIntensity = Math.max(material.emissiveIntensity, 0.2);
                } else if (visualStyle === 'noir' && material.emissive) {
                    material.emissive.set('#000000');
                    material.emissiveIntensity = 0;
                }
            }
        });
    }

    function setScene(sceneData, characters, style) {
        if (STYLE_PRESETS[style]) visualStyle = style;
        rebuild(sceneData, characters);
    }

    function resize() {
        const rect = canvas.parentElement.getBoundingClientRect();
        const width = Math.max(320, Math.round(rect.width));
        const height = Math.round(width * 9 / 16);
        renderer.setSize(width, height, false);
        camera.aspect = width / height;
        camera.updateProjectionMatrix();
    }

    function renderFrame(time) {
        if (disposed) return;
        requestAnimationFrame(renderFrame);
        const t = time * 0.001;
        const shot = descriptor.cameraShot;
        const radius = (shot === 'close' ? 6.2 : shot === 'wide' ? 15.5 : 10.4) * orbit.distance * orbit.wheel;
        const height = shot === 'low' ? 1.6 : shot === 'high' ? 7.8 : shot === 'wide' ? 4.8 : 3.9;
        let yaw = orbit.yaw;
        let targetX = 0;
        let targetY = 1.4;
        let cameraRadius = radius;
        if (descriptor.cameraMotion === 'orbit') yaw += t * 0.09;
        if (descriptor.cameraMotion === 'pan') targetX = Math.sin(t * 0.32) * 1.65;
        if (descriptor.cameraMotion === 'crane') targetY += Math.sin(t * 0.28) * 1.2;
        if (descriptor.cameraMotion === 'push') cameraRadius *= 0.92 + Math.sin(t * 0.24) * 0.07;
        const pitch = Math.max(-0.15, Math.min(1.05, (shot === 'high' ? 0.58 : shot === 'low' ? -0.08 : 0.16) + orbit.pitch));
        camera.position.set(
            targetX + Math.sin(yaw) * Math.cos(pitch) * cameraRadius,
            targetY + Math.sin(pitch) * cameraRadius + (descriptor.cameraMotion === 'crane' ? Math.sin(t * 0.28) * 0.6 : 0),
            Math.cos(yaw) * Math.cos(pitch) * cameraRadius,
        );
        camera.lookAt(targetX, targetY, 0);
        keyLight.position.set(descriptor.lightDirection === 'left' ? -6 : descriptor.lightDirection === 'right' ? 6 : 3,
            9, descriptor.lightDirection === 'back' ? -7 : 5);
        keyLight.intensity = STYLE_PRESETS[visualStyle].keyIntensity * orbit.light;
        figures.forEach((figure, index) => {
            figure.position.y = Math.sin(t * 1.35 + index) * 0.035;
            figure.rotation.y = Math.sin(t * 0.45 + index) * 0.025;
        });
        renderer.render(scene, camera);
    }

    let resizeObserver;
    if (typeof ResizeObserver !== 'undefined') {
        resizeObserver = new ResizeObserver(resize);
        resizeObserver.observe(canvas.parentElement);
    }
    canvas.addEventListener('pointerdown', event => {
        dragging = true;
        lastPointer = { x: event.clientX, y: event.clientY };
        canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener('pointermove', event => {
        if (!dragging) return;
        orbit.yaw -= (event.clientX - lastPointer.x) * 0.006;
        orbit.pitch = Math.max(-0.18, Math.min(0.75, orbit.pitch + (event.clientY - lastPointer.y) * 0.004));
        lastPointer = { x: event.clientX, y: event.clientY };
    });
    canvas.addEventListener('pointerup', () => { dragging = false; });
    canvas.addEventListener('pointercancel', () => { dragging = false; });
    canvas.addEventListener('wheel', event => {
        event.preventDefault();
        orbit.wheel = Math.max(0.58, Math.min(1.85, orbit.wheel * (event.deltaY > 0 ? 1.08 : 0.92)));
    }, { passive: false });
    resize();
    requestAnimationFrame(renderFrame);

    return {
        setScene,
        getStyles() { return Object.keys(STYLE_PRESETS).map(key => ({ key, label: STYLE_PRESETS[key].label })); },
        resize,
        setDistance(value) { orbit.distance = Math.max(0.7, Math.min(1.45, Number(value) / 100)); },
        setLight(value) { orbit.light = Math.max(0.35, Math.min(1.3, Number(value) / 100)); },
        dispose() {
            disposed = true;
            resizeObserver?.disconnect();
            renderer.dispose();
        },
    };
}
