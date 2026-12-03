/* Editable Word versions share the exact content source with the PDF generator. */
const fs = require('node:fs');
const path = require('node:path');
const { Document, Packer, Paragraph, TextRun, HeadingLevel, ExternalHyperlink, ImageRun,
  PageBreak, Footer, PageNumber, AlignmentType, LevelFormat, BorderStyle } = require('./cv-tools/node_modules/docx');
const root = path.resolve(__dirname, '..');
const out = path.join(root, 'artifacts/cv');
const app = path.join(root, 'artifacts/application');
const content = JSON.parse(fs.readFileSync(path.join(out, 'content.json'), 'utf8'));
const ink = '172C32', teal = '17665F';
const run = (text, options = {}) => new TextRun({ text, ...options });
const para = (text, options = {}) => new Paragraph({ children: [run(text)], spacing: { after: 65, line: 245 }, ...options });
const heading = title => new Paragraph({ text: title.toUpperCase(), heading: HeadingLevel.HEADING_1,
  spacing: { before: 145, after: 85 }, keepNext: true,
  border: { bottom: { color: 'D9E7E1', style: BorderStyle.SINGLE, size: 4, space: 4 } } });
const bullet = text => new Paragraph({ text, numbering: { reference: 'cv-bullets', level: 0 }, spacing: { after: 45, line: 245 } });
const entry = (title, org, date = '') => [
  new Paragraph({ children: [run(title, { bold: true, size: 24 })], spacing: { before: 65, after: 20 }, keepNext: true }),
  para(org + (date ? ' | ' + date : ''), { style: 'Meta', keepNext: true }),
];
const link = (text, url) => new ExternalHyperlink({ link: url, children: [run(text, { color: teal, underline: {} })] });

function documentFor(children) {
  return new Document({
    creator: 'Lovender Hellen Kweyu', title: 'Lovender Hellen Kweyu - Data Analyst CV',
    styles: { default: { document: { run: { font: 'Calibri', size: 21, color: ink }, paragraph: { spacing: { after: 65, line: 245 } } } },
      paragraphStyles: [
        { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
          run: { font: 'Calibri', size: 21, bold: true, color: teal }, paragraph: { outlineLevel: 0 } },
        { id: 'Meta', name: 'Metadata', basedOn: 'Normal', run: { size: 19, color: '536369' }, paragraph: { spacing: { after: 60, line: 225 } } },
      ] },
    numbering: { config: [{ reference: 'cv-bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '\u2022', alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 180, hanging: 180 } } } }] }] },
    sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 780, bottom: 750, left: 860, right: 860, footer: 350 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
        children: [run('LOVENDER HELLEN KWEYU  |  ', { size: 16, color: '536369' }), new TextRun({ children: [PageNumber.CURRENT], size: 16 })] })] }) },
      children }],
  });
}

async function writeCV(name, privateVersion, ats) {
  const children = [];
  if (!ats) {
    const portrait = path.join(out, 'portrait-cv.jpg');
    if (fs.existsSync(portrait)) children.push(new Paragraph({ children: [new ImageRun({ type: 'jpg', data: fs.readFileSync(portrait), transformation: { width: 88, height: 105 },
      floating: { horizontalPosition: { relative: 'margin', align: 'right' }, verticalPosition: { relative: 'paragraph', offset: 0 }, wrap: { type: 1, side: 'left' }, margins: { left: 150000 } } })], spacing: { after: 0, line: 1 } }));
  }
  children.push(new Paragraph({ children: [run(content.name, { font: ats ? 'Calibri' : 'Georgia', size: ats ? 36 : 34, bold: ats })], spacing: { after: 90 } }));
  children.push(new Paragraph({ children: [run(content.role, { bold: true, color: teal, size: 22 })], spacing: { after: 100 } }));
  children.push(para(content.location + (privateVersion ? ' | ' + content.phone : ''), { style: 'Meta' }));
  children.push(new Paragraph({ children: [link(content.email, 'mailto:' + content.email)], spacing: { after: 35 } }));
  children.push(new Paragraph({ children: [link(content.linkedin, 'https://' + content.linkedin)], spacing: { after: 35 } }));
  children.push(new Paragraph({ children: [link(content.github, 'https://' + content.github)], spacing: { after: 95 } }));
  children.push(heading('Profile'), para(content.summary));
  children.push(heading('Experience'));
  for (const job of content.experience) {
    children.push(...entry(job.title, job.org, job.date));
    if (job.detail) children.push(para(job.detail, { style: 'Meta' }));
    children.push(...job.bullets.map(bullet));
  }
  children.push(heading('Education'));
  for (const item of content.education) {
    children.push(...entry(item.title, item.org, item.date), para(item.detail));
    if (item.courses) children.push(para('Relevant coursework: ' + item.courses));
  }
  children.push(heading('Technical skills'));
  for (const [label, value] of content.skills) children.push(new Paragraph({ children: [run(label + ' - ', { bold: true }), run(value)], spacing: { after: 60, line: 245 } }));
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(new Paragraph({ children: [run('Selected analysis & projects', { font: ats ? 'Calibri' : 'Georgia', size: 32 })], spacing: { after: 160 } }));
  children.push(heading('Personal portfolio projects | 2026'));
  for (const project of content.projects) {
    children.push(...entry(project.title, project.meta));
    if (project.status.includes('In development')) children.push(para('In development', { style: 'Meta' }));
    children.push(...project.bullets.map(bullet));
  }
  children.push(heading('Additional projects'));
  for (const project of content.earlier) children.push(new Paragraph({ children: [project.url ? link(project.title, project.url) : run(project.title, { bold: true }), run('. ' + project.detail)], spacing: { after: 65, line: 245 } }));
  children.push(heading('Professional development'));
  for (const [label, value] of content.training) children.push(new Paragraph({ children: [run(label + '. ', { bold: true }), run(value)], spacing: { after: 65, line: 245 } }));
  fs.writeFileSync(path.join(out, name + '.docx'), await Packer.toBuffer(documentFor(children)));
}

(async () => {
  await writeCV('Lovender_Hellen_Kweyu_CV', true, false);
  await writeCV('Lovender_Hellen_Kweyu_CV_Public', false, false);
  await writeCV('Lovender_Hellen_Kweyu_ATS', true, true);
  await writeCV('Lovender_Hellen_Kweyu_ATS_Public', false, true);
  const blocks = JSON.parse(fs.readFileSync(path.join(app, 'cover-letter-content.json'), 'utf8'));
  const letter = [new Paragraph({ children: [run('Lovender Hellen Kweyu', { size: 38, font: 'Georgia' })], spacing: { after: 100 } }),
    para('Nairobi, Kenya | lovenderkweyu@gmail.com' + (content.phone ? ' | ' + content.phone : '')),
    ...blocks.map(text => para(text, { spacing: { after: 180, line: 285 } }))];
  fs.writeFileSync(path.join(app, 'Lovender_Kweyu_Cover_Letter_Template.docx'), await Packer.toBuffer(documentFor(letter)));
  console.log('Created five editable Word documents.');
})().catch(error => { console.error(error); process.exit(1); });
