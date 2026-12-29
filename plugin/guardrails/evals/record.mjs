// Writes a change record whose request and plan are filled in, as planning would leave it.
import { readFileSync, writeFileSync } from 'node:fs';

const [template, folder] = process.argv.slice(2);
const { TITLE: title, DONE_WHEN: done, PLAN: plan } = process.env;
const slug = '2030-01-15-' + title.toLowerCase().replace(/[^a-z]+/g, '-').slice(0, 40).replace(/-$/, '');
const fill = (text, heading, body) => {
  const empty = `## ${heading}\n\n_Not filled in yet._`;
  if (!text.includes(empty)) throw new Error(`The record template has no empty "${heading}"`);
  return text.replace(empty, () => `## ${heading}\n\n${body}`);
};

let text = readFileSync(template, 'utf8')
  .replace('<date>-<slug>', slug)
  .replace(/^title: .*$/m, () => `title: ${title}`)
  .replace(/^source: .*$/m, 'source: asked in chat')
  .replace(/^updated: .*$/m, 'updated: 2030-01-15 by planning');
text = fill(text, '1. Request', `- **Asked:** "${title}."\n- **Confirmed:** by the person, 2030-01-15.`);
text = fill(text, '2. Plan', plan || `- **Done when:** ${done}
- **Leaving alone:** everything else works as it does today.
- **Likely impact:** only the file being changed.
- **How it will be verified:** the existing tests, plus a test for each outcome that changes behavior.
- **Undo:** revert the commit.
- **Approval:** not needed.`);
writeFileSync(`${folder}/${slug}.md`, text);
