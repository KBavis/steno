// Writes a change record whose request and plan are filled in, as agreeing to it would leave it.
import { readFileSync, writeFileSync } from 'node:fs';

const [template, folder] = process.argv.slice(2);
const { TITLE: title, DONE_WHEN: done, PLAN: plan, BRANCH: branch } = process.env;
const slug = '2030-01-15-' + title.toLowerCase().replace(/[^a-z]+/g, '-').slice(0, 40).replace(/-$/, '');
const fill = (text, heading, body) => {
  const empty = `## ${heading}\n\n_Not filled in yet._`;
  if (!text.includes(empty)) throw new Error(`The record template has no empty "${heading}"`);
  return text.replace(empty, () => `## ${heading}\n\n${body}`);
};

let text = `---
id: history/${slug}
title: ${title}
pillar: history
status: guess
source: asked in chat
updated: 2030-01-15 by Steno
---

${readFileSync(template, 'utf8')}`;
if (branch) text = fill(text, 'Status', `- **Phase:** 2 of 4, Build\n- **Done:** you agreed on 2030-01-15\n- **Where:** branch \`${branch}\``);
text = fill(text, '1. Request', `- **Asked:** "${title}."\n- **Confirmed:** by the person, 2030-01-15.`);
text = fill(text, '2. Plan', plan || `- **Done when:** ${done}
- **Leaving alone:** everything else works as it does today.
- **Likely impact:** only the file being changed.
- **How it will be verified:** the existing tests, plus a test for each outcome that changes behavior.
- **Undo:** revert the commit.
- **Approval:** not needed.`);
writeFileSync(`${folder}/${slug}.md`, text);
