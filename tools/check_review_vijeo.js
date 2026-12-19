// Uruchamianie offline: node tools/check_review_vijeo.js
// Wykonujemy wygenerowane akcje z synchronicznymi atrapami tagów. Odbiór w Vijeo
// nadal musi sprawdzić harmonogram, jakość odczytów i opóźnienie zapisu do PLC.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const read = file => fs.readFileSync(path.join(__dirname, file), 'utf8');
const actions = JSON.parse(read('../outputs/vijeo-fix/actions.json'));
const rows = read('vijeo_controls.csv').trim().split(/\r?\n/).slice(1).map(row => {
    const [panel, name, label, group, code] = row.split(';');
    return {panel: +panel, name, label, group: +group, code: +code};
});
const base = '_SoM.KEB1.Application.';
const hmi = base + 'GVL_HMI.';
const v2 = hmi + 'hmiV2.';
const frame = hmi + 'diManualFrame';
const frameAck = hmi + 'diManualFrameAck';
const reply = hmi + 'diManualReply';
const ready = base + 'GVL_Station.ManualFrameReady';
const link = v2 + 'link.';
const tx = [
    [1, '03', 'robotDisable'],
    [112, '13', 'elevatorMaintenanceToggle'],
    [1, '09', 'modeAuto'],
    [125, '02', 'station5ParamApply'],
    [125, '09', 'station5ParamReload'],
    [1, 'ResetStanu', 'station1ResetState'],
    [2, '05', 'pause'],
    [2, '06', 'resume'],
];
const cleanupKeys = [...tx.map(([, , key]) => key),
    ...Array.from({length: 4}, (_, i) => 'station' + (i + 2) + 'ResetState')];

const compiled = new Map();
function compile(source) {
    if (!compiled.has(source)) {
        // Obsługiwany podzbiór skryptów Java. Dzielenie int obcina część ułamkową.
        const code = source.replace(/\b(?:int|boolean)\s+/g, 'let ')
            .replace(/([\w.]+(?:\.getIntValue\(\))?)\s*\/\s*(\d+)/g, 'Math.trunc($1 / $2)');
        assert.doesNotMatch(code.replace(/Math\.trunc\([^\/]+\/ \d+\)/g, ''), /\//,
            'Nieobsługiwane dzielenie w skrypcie Vijeo');
        compiled.set(source, new vm.Script('"use strict"; {\n' + code + '\n}'));
    }
    return compiled.get(source);
}

class Tag {
    value = 0;
    quality = true;
    getIntValue() { return this.value; }
    isDataQualityGood() { return this.quality; }
    write(n) {
        assert.ok(Number.isInteger(n) && n >= -2147483648 && n <= 2147483647, 'Zakres int: ' + n);
        this.value = n;
    }
}

const tagNames = new Set(Array.from(JSON.stringify(actions).replaceAll('\\n', ' ')
    .matchAll(/([\w.]+)\.(?:write|getIntValue|isDataQualityGood)\(/g), m => m[1]));
class Panel {
    constructor(id = 1, fresh = true) {
        this.tags = {};
        const globals = {};
        for (const name of tagNames) {
            const parts = name.split('.');
            const key = parts.pop();
            const container = parts.reduce((obj, item) => obj[item] ??= {}, globals);
            container[key] = this.tags[name] = new Tag();
        }
        this.context = vm.createContext(globals, {codeGeneration: {strings: false, wasm: false}});
        this.set(ready, 1);
        this.set(link + 'uiContractVersion', 4);
        this.set(link + 'xDataValid', 1);
        this.run(actions.open['1']);
        if (fresh) this.session(2);
        this.open(id);
    }
    get(name) { return this.tags[name].value; }
    set(name, value) { this.tags[name].write(value); }
    run(source) { compile(source).runInContext(this.context); }
    publish(acknowledge = true) {
        if (acknowledge && this.tags[frameAck].quality) this.set(frameAck, this.get(frame));
        this.run(actions.periodic.Manual_100ms);
    }
    open(id) {
        this.set('_CurPanelID', id);
        this.publish();
        this.publish();
        this.publish();
    }
    touch(number, phase = 0) {
        const name = /^\d+$/.test(number) ? 'Commutateur' + number : number;
        this.run(actions.buttons[this.get('_CurPanelID')][name][phase]);
    }
    session(ticks = 1, fresh = true) {
        for (let i = 0; i < ticks; ++i) {
            if (fresh) this.set(link + 'uiPlcHeartbeat', (this.get(link + 'uiPlcHeartbeat') + 1) % 65536);
            this.run(actions.periodic.Manual_Session);
        }
    }
    arm(service = false) {
        this.session(4);
        this.run(actions.arm);
        assert.equal(this.get(link + 'xArmReq'), 1);
        this.set(link + 'udiSessionId', 23);
        this.set(link + (service ? 'xElevatorServiceArmed' : 'xArmed'), 1);
        this.session();
        assert.equal(this.get('ComSession'), 23);
        assert.equal(this.get(link + 'xArmReq'), 0);
    }
}

test('66 przypisań przycisków, przytrzymanie i zwolnienie', () => {
    assert.equal(rows.length, 66);
    assert.equal(new Set(rows.map(r => [r.panel, r.name].join('/'))).size, 66);
    assert.deepEqual([...tagNames].filter(n => !n.startsWith('_')).sort(), actions.locals);
    for (const {panel, name, label, group, code} of rows) {
        const [press, hold, release] = actions.buttons[panel][name];
        const p = new Panel(panel);
        const neutral = group * 1048576 + (group === 7 ? code - (code % 4) : 0);
        const owner = group * 1048576 + code;
        assert.equal(p.get(frame) % 8388608, neutral, label);
        p.set('ManualSeq', 254);
        p.run(press);
        assert.equal(p.get('ManualOwner'), owner, label);
        p.publish();
        assert.equal(p.get(frame), 255 * 8388608 + owner, label);
        p.publish(); // Brak nowego Hold nie odświeża ruchu.
        assert.equal(p.get('ManualSeq'), 255, label);
        p.run(hold);
        p.publish();
        assert.equal(p.get(frame), 8388608 + owner, label);
        p.run(release);
        assert.equal(p.get('ManualDown'), 0, label);
        p.publish();
        assert.equal(p.get(frame), 2 * 8388608 + neutral, label);
    }
});

test('kolejna próbka oczekuje na echo PLC, zwolnienie wysyła neutralną od razu', () => {
    const p = new Panel(112);
    const neutral = p.get(frame);
    p.touch('09');
    p.publish(false);
    assert.equal(p.get(frame), neutral);
    p.publish();
    const active = p.get(frame);
    assert.equal(active % 8388608, 2 * 1048576 + 4);
    p.touch('09', 1);
    p.publish(false);
    p.touch('09', 1);
    p.publish(false);
    assert.equal(p.get(frame), active);
    p.publish();
    assert.equal(p.get(frame), active + 8388608);
    p.touch('09', 2);
    p.publish(false);
    assert.equal(p.get(frame) % 8388608, 2 * 1048576);
    assert.equal(p.get('ManualBarrier'), 1);
    const released = p.get(frame);
    p.publish(false);
    assert.equal(p.get(frame), released);
    p.publish();
    assert.equal(p.get('ManualBarrier'), 0);
});

test('brak echa podczas gestu kasuje właściciela', () => {
    const p = new Panel(112);
    p.touch('09');
    p.publish();
    for (let i = 0; i < 5; i++) {
        p.touch('09', 1);
        p.publish(false);
    }
    assert.equal(p.get(frame), 0);
    assert.equal(p.get('ManualOwner'), -1);
});

test('przy braku echa neutralna próbka jest ponawiana z tym samym numerem', () => {
    const p = new Panel();
    const pending = p.get(frame);
    const seq = p.get('ManualSeq');
    for (let i = 0; i < 10; i++) p.publish(false);
    assert.equal(p.get(frame), pending);
    assert.equal(p.get('ManualSeq'), seq);
    assert.equal(p.get('ManualBarrier'), 1);
    p.publish();
    assert.notEqual(p.get(frame), pending);
    assert.equal(p.get('ManualBarrier'), 0);
});

test('114 dopuszcza tylko próbkę neutralną', () => {
    for (const [id, group] of [[114, 4]]) {
        const p = new Panel(id);
        for (const button of Object.values(actions.buttons[id] ?? {})) {
            assert.deepEqual(button, ['', '', '']);
        }
        assert.equal(p.get(frame) % 8388608, group * 1048576);
        p.set('ManualOwner', group * 1048576 + 1);
        p.set('ManualDown', 1);
        p.set('ManualTouch', 1);
        p.publish();
        assert.equal(p.get(frame), 0);
    }
});

test('błędny właściciel, jednoczesne przyciski i zmiana ekranu', () => {
    for (const fail of [
        p => p.touch('10', 2),
        p => p.touch('10'),
        p => p.set('ManualOwner', 1048577),
        p => p.set('_CurPanelID', 113),
        p => p.set(ready, 0),
    ]) {
        const p = new Panel(112);
        p.touch('09');
        p.publish();
        p.touch('09', 1);
        fail(p);
        p.publish();
        assert.equal(p.get(frame), 0);
        assert.ok(p.get('ManualOwner') <= 0);
    }
    const p = new Panel(112);
    p.touch('09');
    p.touch('09', 2);
    p.publish();
    assert.equal(p.get(frame) % 8388608, 2 * 1048576);
    assert.equal(p.get('ManualResult'), -1);
});

test('utrata jakości podczas ruchu wymaga zwolnienia i nowego dotyku', () => {
    for (const key of [ready, reply, frame, frameAck, link + 'uiActivePanel']) {
        const p = new Panel(112);
        p.touch('09');
        p.publish();
        const activeFrame = p.get(frame);
        p.tags[key].quality = false;
        p.touch('09', 1);
        p.publish();
        assert.ok(p.get('ManualOwner') <= 0);
        assert.equal(p.get(frame), key === frame ? activeFrame : 0);
        p.tags[key].quality = true;
        p.touch('09', 1);
        p.publish();
        assert.equal(p.get(frame), 0);
        p.touch('09', 2);
        p.publish();
        p.publish();
        p.publish(); // Potwierdzenie odbioru neutralnej próbki przed nowym gestem.
        p.touch('09');
        p.publish();
        assert.equal(p.get(frame) % 8388608, 2 * 1048576 + 4);
    }
});

test('diManualReply wymaga nowej odpowiedzi z właściwą sekwencją', () => {
    for (const result of [1, 30, 50]) {
        const p = new Panel(121);
        const seq = p.get('ManualSeq') + 1;
        p.set(reply, 65536 + seq * 256 + 1);
        p.touch('02');
        p.publish();
        p.touch('02', 2);
        p.publish();
        assert.equal(p.get('ManualWait'), seq);
        p.set(reply, 2 * 65536 + (seq + 1) * 256 + result);
        p.publish();
        assert.equal(p.get('ManualWait'), seq);
        p.touch('09');
        p.publish();
        p.touch('09', 2);
        p.publish();
        assert.equal(p.get('ManualWait'), seq, 'Inny przycisk unieważnił oczekiwanie');
        p.set(reply, 3 * 65536 + seq * 256 + result);
        p.publish();
        assert.equal(p.get('ManualWait'), 0);
        assert.equal(p.get('ManualResult'), result);
    }
});

test('brak odpowiedzi Manual kończy się odmową', () => {
    const p = new Panel();
    p.touch('01');
    p.publish();
    p.touch('01', 2);
    for (let i = 0; i < 32; ++i) p.publish();
    assert.equal(p.get('ManualWait'), 0);
    assert.equal(p.get('ManualResult'), -1);
});

test('oczekiwanie na odpowiedź Manual blokuje ARM i TX', () => {
    const p = new Panel();
    p.arm();
    p.touch('01');
    p.publish();
    p.touch('01', 2);
    p.publish();
    assert.ok(p.get('ManualWait') > 0);
    p.run(actions.arm);
    assert.equal(p.get(link + 'xArmReq'), 0);
    p.set(v2 + 'permit.robotDisable.xAllowed', 1);
    p.touch('03');
    assert.equal(p.get('ComTx'), 0);
});

test('błędna wersja, utrata jakości lub brak zmian heartbeat przerywa ruch i sesję', () => {
    for (const cause of ['version', 'quality', 'timeout']) {
        const p = new Panel();
        p.arm();
        p.open(112);
        p.touch('09');
        p.publish();
        assert.equal(p.get(frame) % 8388608, 2 * 1048576 + 4);
        if (cause === 'version') p.set(link + 'uiContractVersion', 3);
        if (cause === 'quality') p.tags[link + 'uiPlcHeartbeat'].quality = false;
        p.session(cause === 'timeout' ? 30 : 1, false);
        p.touch('09', 1);
        p.publish();
        assert.equal(p.get(frame), 0, cause);
        assert.equal(p.get('ComSession'), 0, cause);
        assert.equal(p.get('ComReady'), 0, cause);
    }
});

test('restart z xReq=xAck=1 czeka na zwolnienie wszystkich kanałów', () => {
    const p = new Panel(1, false);
    p.set(link + 'xArmReq', 1);
    for (const key of cleanupKeys) {
        p.set(v2 + 'cmd.' + key + '.xReq', 1);
        p.set(v2 + 'rsp.' + key + '.xAck', 1);
    }
    p.session(4);
    assert.equal(p.get(link + 'xArmReq'), 0);
    p.run(actions.arm);
    assert.equal(p.get(link + 'xArmReq'), 0);
    for (const key of cleanupKeys) {
        assert.equal(p.get(v2 + 'cmd.' + key + '.xReq'), 0, key);
        assert.equal(p.get('ComReady'), 0, key);
        p.set(v2 + 'rsp.' + key + '.xAck', 0);
        p.session();
    }
    assert.equal(p.get('ComReady'), 1);
    assert.equal(p.get('ComSession'), 0);
});

test('ARM wymaga nowej sesji, ważnych danych i zmiennego heartbeat PLC', () => {
    const p = new Panel(1, false);
    p.set(link + 'uiPlcHeartbeat', 12345);
    p.set(link + 'udiSessionId', 22);
    p.set(link + 'xArmed', 1);
    p.session(4, false);
    assert.equal(p.get('ComReady'), 0);
    p.publish();
    assert.equal(p.get(frame), 0);
    p.run(actions.arm);
    assert.equal(p.get(link + 'xArmReq'), 0, 'Brak pierwszej zmiany heartbeat');
    p.session(4);
    p.run(actions.arm);
    p.session(2);
    assert.equal(p.get(link + 'xArmReq'), 1);
    assert.equal(p.get('ComSession'), 0);
    p.session(52);
    assert.equal(p.get(link + 'xArmReq'), 0);
    assert.equal(p.get('ComResult'), -1);
    p.arm();
    p.session(101, false);
    assert.equal(p.get('ComSession'), 0);
    assert.equal(p.get('ComReady'), 0);
    p.set(link + 'udiSessionId', 24);
    p.session(4);
    assert.equal(p.get('ComSession'), 0);
});

test('powrót jakości musi poprzedzać nową zmianę heartbeat i ponowne ARM', () => {
    const p = new Panel();
    p.arm();
    const heartbeat = link + 'uiPlcHeartbeat';
    p.tags[heartbeat].quality = false;
    p.session();
    p.tags[heartbeat].quality = true;
    p.set(heartbeat, 65535);
    p.session(4, false);
    p.publish();
    assert.equal(p.get(frame), 0);
    assert.equal(p.get('ComReady'), 0);
    p.session(); // Naturalne przejście UINT z 65535 na 0.
    p.publish();
    assert.equal(p.get('ComReady'), 1);
    assert.equal(p.get('ComSession'), 0);
    assert.equal(p.get(frame) % 8388608, 7 * 1048576);
    p.run(actions.arm);
    p.set(link + 'udiSessionId', 24);
    p.session();
    assert.equal(p.get('ComSession'), 24);
});

function command(panel, number, key) {
    const p = new Panel();
    p.arm(panel === 112);
    p.open(panel);
    const req = v2 + 'cmd.' + key + '.';
    const ack = v2 + 'rsp.' + key + '.';
    const permit = v2 + 'permit.' + key + '.xAllowed';
    const press = () => {
        p.touch(number);
        if (key.endsWith('ResetState')) {
            assert.equal(p.get(req + 'xReq'), 0);
            assert.equal(p.get('ComTx'), 0);
            p.run(actions.buttons[panel].PotwierdzReset[0]);
        }
    };
    const run = () => {
        p.session();
        p.run(actions.periodic['Manual_' + key]);
    };
    press();
    assert.equal(p.get('ComTx'), 0, 'Nie wolno przyjąć polecenia bez zgody PLC');
    p.set(permit, 1);
    press();
    assert.ok(p.get('ComTx') > 0, key);
    assert.equal(p.get(req + 'xReq'), 0, key);
    assert.equal(p.get(req + 'udiRequestId'), 1);
    assert.equal(p.get(req + 'udiSessionId'), 23);
    p.tags[req + 'udiRequestId'].quality = false;
    run();
    assert.equal(p.get(req + 'xReq'), 0);
    p.tags[req + 'udiRequestId'].quality = true;
    return {p, req, ack, permit, run};
}

test('Wspólny ResetStanu jest tylko na HOME i wymaga potwierdzenia', () => {
    for (let panel = 121; panel <= 125; panel++) {
        assert.deepEqual(actions.buttons[panel].Commutateur03, ['', '', '']);
        assert.equal(actions.buttons[panel].PotwierdzReset, undefined);
        assert.equal(actions.buttons[panel].AnulujReset, undefined);
    }
    for (let n = 2; n <= 5; n++) {
        assert.equal(actions.periodic['Manual_station' + n + 'ResetState'], undefined);
    }
    const key = 'station1ResetState';
    const panel = 1;
    for (const interruption of ['cancel', 'timeout', 'panel', 'permit', 'session']) {
        const p = new Panel();
        p.arm();
        const permit = v2 + 'permit.' + key + '.xAllowed';
        const confirm = actions.buttons[panel].PotwierdzReset[0];
        p.set(permit, 1);
        p.run(confirm);
        assert.equal(p.get('ComTx'), 0);
        p.touch('ResetStanu');
        assert.equal(p.get('ComConfirmPanel'), panel);
        assert.equal(p.get('ComTx'), 0);
        assert.equal(p.get('ComSeq'), 0);
        if (interruption === 'cancel') p.run(actions.buttons[panel].AnulujReset[0]);
        if (interruption === 'timeout') p.session(100);
        if (interruption === 'panel') { p.open(121); p.open(panel); }
        if (interruption === 'permit') p.set(permit, 0);
        if (interruption === 'session') { p.set(link + 'xArmed', 0); p.session(); }
        p.run(confirm);
        assert.equal(p.get('ComConfirmPanel'), 0);
        assert.equal(p.get('ComTx'), 0, key + ' ' + interruption);
        for (let n = 1; n <= 5; n++) {
            assert.equal(p.get(v2 + 'cmd.station' + n + 'ResetState.xReq'), 0);
        }
    }
});

for (const [panel, number, key] of tx) {
    test('TX ' + key + ' sprawdza dane przed xReq i oczekuje na opadanie xAck', () => {
        const {p, req, ack, run} = command(panel, number, key);
        run();
        assert.equal(p.get(req + 'xReq'), 1);
        p.touch(number);
        assert.equal(p.get('ComSeq'), 1);
        p.set(ack + 'udiRequestId', 1);
        p.set(ack + 'udiSessionId', 23);
        p.set(ack + 'uiResult', 2);
        p.set(ack + 'uiReason', 30);
        p.set(ack + 'xAck', 1);
        run();
        assert.equal(p.get(req + 'xReq'), 0);
        assert.equal(p.get('ComResult'), 2);
        assert.equal(p.get('ComReason'), 30);
        run();
        assert.ok(p.get('ComTx') > 0);
        p.set(ack + 'xAck', 0);
        run();
        assert.equal(p.get('ComTx'), 0);
    });
}

test('utrata zgody po przygotowaniu żądania blokuje xReq', () => {
    const {p, req, permit, run} = command(...tx[0]);
    p.set(permit, 0);
    run();
    assert.equal(p.get(req + 'xReq'), 0);
    assert.equal(p.get('ComResult'), -1);
});

test('TX po utracie jakości, obcym ACK lub timeout wymaga ponownego ARM', () => {
    for (const cause of ['quality', 'session', 'request', 'timeout']) {
        const {p, req, ack, run} = command(...tx[0]);
        run();
        assert.equal(p.get(req + 'xReq'), 1);
        if (cause === 'quality') {
            p.tags[link + 'uiPlcHeartbeat'].quality = false;
        } else if (cause !== 'timeout') {
            p.set(ack + 'udiRequestId', cause === 'request' ? 2 : 1);
            p.set(ack + 'udiSessionId', cause === 'session' ? 22 : 23);
            p.set(ack + 'uiResult', 1);
            p.set(ack + 'xAck', 1);
        }
        for (let i = 0; i < (cause === 'timeout' ? 102 : 1); ++i) run();
        assert.equal(p.get('ComSession'), 0, cause);
        assert.equal(p.get('ComResult'), -1, cause);
        p.tags[link + 'uiPlcHeartbeat'].quality = true;
        p.session(4);
        assert.equal(p.get(req + 'xReq'), 0, cause);
        p.set(ack + 'xAck', 0);
        p.session(2);
        assert.equal(p.get('ComTx'), 0, cause);
        assert.equal(p.get('ComSession'), 0, cause);
    }
});
