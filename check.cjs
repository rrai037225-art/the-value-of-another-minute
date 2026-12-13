const fs = require('fs'),
  vm = require('vm'),
  assert = require('assert');
let db = {};
function load(file) {
  const nodes = {},
    get = (id) =>
      (nodes[id] ??= {
        value: 25,
        style: {},
        children: [],
        appendChild(b) {
          this.children.push(b);
        },
        setAttribute(k, v) {
          this[k] = v;
        },
      });
  const c = {
    document: {
      getElementById: get,
      createElement: () => ({
        setAttribute(k, v) {
          this[k] = v;
        },
      }),
    },
    localStorage: {
      getItem: (k) => db[k],
      setItem(k, v) {
        db[k] = v;
      },
    },
    confirm: () => true,
  };
  vm.runInNewContext(fs.readFileSync(file, 'utf8').split('<script>')[1].split('</script>')[0], c);
  return { nodes, c };
}
const { model } = load('index.html').c;
assert.deepEqual(
  [0, 20, 25, 100].map((p) => model(p)),
  [-1, 0, 0.25, 4],
);
assert.equal(model(25, 3, 1), 0);
assert.equal(model(25, 4, 2), -0.5);
const calculator = load('index.html').nodes;
for (const [i, value] of ['+0.25', '0.00', '-0.50'].entries()) {
  calculator.rules.children[i].onclick();
  assert.equal(calculator.ev.textContent, value + ' per attempt');
}
let { nodes: n, c } = load('Practice.html');
function pick(id, i) {
  n[id].children[i].onclick();
}
pick('subject', 0);
n.practice.value = '2026-04-12';
n.practice.oninput();
for (let i = 0; i < 27; i++) {
  if (i === 2) ({ nodes: n, c } = load('Practice.html'));
  if (i === 10) {
    pick('subject', 1);
    n.practice.value = '2026-05-01';
    n.practice.oninput();
  }
  assert(n.add.disabled);
  assert.equal(n.q.textContent.split(' ')[0], 'Q' + String(i + 1).padStart(2, '0'));
  pick('answer', 0);
  pick('decision', i % 2);
  n.conf.value = i < 10 ? 20 : 80;
  n.conf.oninput();
  assert(!n.add.disabled);
  n.form.onsubmit({ preventDefault() {} });
  assert.equal(JSON.parse(db.readerPracticeV1).rows[i].subject, i < 10 ? 'Maths' : 'Physics');
}
assert.equal(n.q.textContent.split(' ')[0], 'Q28');
c.grade(0, 'Correct');
c.grade(1, 'Wrong');
assert(!c.controls({ d: 'Skip' }, 1).includes('button'));
assert(n.out.textContent.includes('Correct: 1/1'));
let csv;
c.save = (f, t) => (csv = t);
n.csv.onclick();
assert(csv.includes('Maths,Q01,Correct') && csv.includes('Maths,Q02,,2026-04-12,Solo'));
assert(csv.includes('Q01,Correct,2026-04-12'));
assert(csv.includes('Q11,,2026-05-01'));
assert.equal(csv.split('\n').length, 28);
assert.equal(n.list.innerHTML, '');
({ nodes: n, c } = load('Practice.html'));
assert.equal(n.q.textContent.split(' ')[0], 'Q01');
c.save = (f, t) => assert.equal(t, csv);
n.again.onclick();
pick('decision', 1);
assert(!n.add.disabled);
n.form.onsubmit({ preventDefault() {} });
pick('decision', 0);
pick('answer', 1);
n.guess.onclick();
n.form.onsubmit({ preventDefault() {} });
c.document.getElementById('key').value = '-B';
n.score.onsubmit({ preventDefault() {} });
assert(n.out.textContent.includes('Correct: 1/1'));
assert(c.csvText().includes('Skip,,Physics,Q01,,2026-05-01,Solo'));
console.log('27 records, reload, skip, export, recovery and scoring passed');
c.confirm = () => false;
n.clearRecent.onclick();
assert.equal(JSON.parse(db.readerPracticeV1).rows.length, 2);
c.confirm = () => true;
n.clearRecent.onclick();
assert(n.clearRecent.disabled && n.csv.disabled && n.results.hidden);
({ nodes: n, c } = load('Practice.html'));
assert.equal(n.list.innerHTML, '');
assert.equal(n.q.textContent.split(' ')[0], 'Q01');
assert.equal(n.practice.value, '2026-05-01');
assert.equal(JSON.parse(db.readerPracticeV1).subject, 'Physics');
c.save = (f, t) => assert.equal(t, csv);
n.again.onclick();
console.log('Clear, cancel, reload, preferences and last CSV passed');
n.person.value = '=bad,alias';
n.person.oninput();
pick('decision', 1);
assert(n.add.disabled);
n.person.value = 'Cedar_17';
n.person.oninput();
pick('answer', 1);
pick('decision', 0);
n.guess.onclick();
n.clearChoice.onclick();
assert(n.add.disabled && n.clearChoice.disabled);
assert(n.answer.children.every((b) => b['aria-pressed'] === 'false'));
pick('answer', 1);
pick('nextStep', 0);
n.future.value = '65';
n.lock.onclick();
assert(n.lock.disabled && n.person.disabled);
pick('decision', 1);
n.clearChoice.onclick();
assert(!n.add.disabled);
n.form.onsubmit({ preventDefault() {} });
assert(n.person.disabled && !n.future.disabled);
function row(idx) {
  const [head, ...data] = c.csvText().split('\n');
  return Object.fromEntries(head.split(',').map((k, i) => [k, data[idx].split(',')[i]]));
}
let x = row(0);
assert.equal(x.participant_id, 'Cedar_17');
assert.equal(x.solve_sec, '');
assert.equal(x.checkpoint_next_step, 'Yes');
assert.equal(x.checkpoint_forecast_pct, '65');
assert.equal(x.checkpoint_answer, 'B');
assert.equal(x.answer, '');
assert.equal(x.checkpoint_sec, '');
assert.equal(x.skip_best_correct, '');
assert(!n.start && !n.cancelTimer);
n.clearRecent.onclick();
assert(!n.person.disabled);
n.person.value = 'Oak-2';
n.person.oninput();
pick('decision', 1);
n.form.onsubmit({ preventDefault() {} });
assert.equal(row(0).participant_id, 'Oak-2');
console.log('Custom IDs, switching, clearing, skips and untimed checkpoint passed');
