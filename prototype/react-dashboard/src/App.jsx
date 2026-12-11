import {Badge} from '@astryxdesign/core/Badge';
import {Button} from '@astryxdesign/core/Button';
import {Heading} from '@astryxdesign/core/Heading';
import {Link} from '@astryxdesign/core/Link';
import {Stack} from '@astryxdesign/core/Stack';
import {Table} from '@astryxdesign/core/Table';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {useState} from 'react';
import {items, sections} from './data.js';

const STATUS = {Active: 'info', Resolved: 'success', Blocked: 'error'};

function Overview({onOpen}) {
  const columns = [
    {key: 'id', header: 'ID', width: 90},
    {
      key: 'titel',
      header: 'Titel',
      renderCell: item => <Link href="#" onClick={e => { e.preventDefault(); onOpen(item); }}>{item.titel}</Link>,
    },
    {key: 'status', header: 'TFS-Status', width: 140, renderCell: item => <Badge label={item.status} variant={STATUS[item.status] ?? 'neutral'} />},
    {key: 'doku', header: 'Doku-Status', width: 200, renderCell: item => <Badge label={item.doku} variant="neutral" />},
    {key: 'url', header: '', width: 100, renderCell: item => (item.url ? <Link href={item.url}>Azure ↗</Link> : null)},
  ];
  return (
    <Stack gap={4}>
      <Stack gap={1}>
        <Heading level={1}>Work-Item-Übersicht</Heading>
        <Text color="secondary">Abteilung: DI AUT SP SYS IM 4 · Stand: 11.12.2026 09:30 · Ausgeblendet: Done, Closed, Completed</Text>
      </Stack>
      <Heading level={2}>DI AUT SP SYS IM 4 ({items.length} Work Items)</Heading>
      <Table data={items} columns={columns} idKey="id" hasHover />
    </Stack>
  );
}

function Detail({item, onBack}) {
  const [values, setValues] = useState(() => sections.map(s => s[2]));
  return (
    <Stack gap={4}>
      <Link href="#" onClick={e => { e.preventDefault(); onBack(); }}>← Übersicht</Link>
      <Heading level={1}>Task {item.id}: {item.titel}</Heading>
      <Stack direction="horizontal" gap={2}>
        <Badge label={`TFS: ${item.status}`} variant={STATUS[item.status] ?? 'neutral'} />
        <Badge label={`Doku: ${item.doku}`} variant="neutral" />
      </Stack>
      {sections.map(([title, hint], i) => (
        <Stack key={title} gap={1}>
          <Heading level={2}>{title}</Heading>
          <Text color="secondary">{hint}</Text>
          <TextArea label={title} value={values[i]} onChange={v => setValues(values.map((x, j) => (j === i ? v : x)))} />
        </Stack>
      ))}
      <Stack direction="horizontal" gap={2}>
        <Button label="Als Markdown exportieren" />
      </Stack>
    </Stack>
  );
}

export function App() {
  const [item, setItem] = useState(null);
  return (
    <main style={{maxWidth: 1152, margin: '0 auto', padding: 24}}>
      {item ? <Detail item={item} onBack={() => setItem(null)} /> : <Overview onOpen={setItem} />}
    </main>
  );
}
