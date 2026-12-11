// Copyright (c) Meta Platforms, Inc. and affiliates.

'use client';

/**
 * Work-Item-Übersicht: Canvas-Look (grauer Grund, weiße Panels, Top-Bar).
 * Daten kommen vom lokalen Python-Server (/api/…), gruppiert nach Status.
 *
 *   > 1024px  Top-Bar | Liste | Details (480)
 *   <= 1024px Details öffnen sich in einem Bottom-Sheet
 */

import {useCallback, useEffect, useMemo, useRef, useState, type CSSProperties} from 'react';

import {
  loadDetail,
  loadOverview,
  runAction,
  type Detail,
  type Item,
  type Overview,
  type StatusClass,
} from './api';

import {
  HStack,
  Layout,
  LayoutContent,
  LayoutHeader,
  StackItem,
  VStack,
} from '@astryxdesign/core/Layout';
import {Avatar} from '@astryxdesign/core/Avatar';
import {Banner} from '@astryxdesign/core/Banner';
import {Breadcrumbs, BreadcrumbItem} from '@astryxdesign/core/Breadcrumbs';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {Heading, Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {IconButton} from '@astryxdesign/core/IconButton';
import {Icon} from '@astryxdesign/core/Icon';
import {Divider} from '@astryxdesign/core/Divider';
import {EmptyState} from '@astryxdesign/core/EmptyState';
import {List, ListItem} from '@astryxdesign/core/List';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {
  PowerSearch,
  usePowerSearchConfig,
} from '@astryxdesign/core/PowerSearch';
import type {PowerSearchFilter} from '@astryxdesign/core/PowerSearch';
import {Spinner} from '@astryxdesign/core/Spinner';
import {StatusDot} from '@astryxdesign/core/StatusDot';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Token} from '@astryxdesign/core/Token';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {BottomSheet} from '@astryxdesign/core/BottomSheet';
import {useToast} from '@astryxdesign/core/Toast';
import {
  ClipboardDocumentIcon,
  DocumentTextIcon,
  MoonIcon,
  SunIcon,
} from '@heroicons/react/24/outline';

const PANEL: CSSProperties = {
  backgroundColor: 'var(--color-background-surface)',
  border: '1px solid var(--color-border)',
  borderRadius: 'var(--radius-container)',
  overflow: 'hidden',
  minHeight: 0,
};

const styles: Record<string, CSSProperties> = {
  topBar: {
    padding: 'var(--spacing-2) var(--spacing-4)',
    backgroundColor: 'var(--color-background-surface)',
    borderBottom: '1px solid var(--color-border)',
  },
  body: {
    flex: 1,
    minHeight: 0,
    padding: 'var(--spacing-3)',
    backgroundColor: 'var(--color-background-body)',
  },
  listPanel: {...PANEL, height: '100%'},
  inspectorPanel: {
    ...PANEL,
    width: 480,
    flexShrink: 0,
    height: '100%',
    overflowY: 'auto',
  },
  searchRow: {padding: 'var(--spacing-3)'},
  groupHeader: {
    padding: 'var(--spacing-2) var(--spacing-3)',
    backgroundColor: 'var(--color-background-muted)',
  },
  rows: {overflowY: 'auto', minHeight: 0},
  inspector: {padding: 'var(--spacing-4)'},
  pre: {whiteSpace: 'pre-wrap', margin: 0, fontFamily: 'inherit'},
};

const CLASS_ORDER: Record<StatusClass, number> = {active: 0, blocked: 1, other: 2, done: 3};
const STATUS_DOT: Record<StatusClass, 'accent' | 'error' | 'success' | 'neutral'> = {
  active: 'accent',
  blocked: 'error',
  done: 'success',
  other: 'neutral',
};
const STATUS_TOKEN: Record<StatusClass, 'blue' | 'red' | 'green' | 'gray'> = {
  active: 'blue',
  blocked: 'red',
  done: 'green',
  other: 'gray',
};

const fieldDefs = [
  {key: 'title', type: 'string', label: 'Titel'},
  {key: 'status', type: 'string', label: 'TFS-Status'},
  {key: 'doku', type: 'string', label: 'Doku-Status'},
  {key: 'assignee', type: 'string', label: 'Zugewiesen'},
] as const;

/** Verschiedene Status im Original, Reihenfolge: aktiv, blockiert, sonstige, erledigt. */
function statusList(items: Item[]): {status: string; statusClass: StatusClass}[] {
  const seen = new Map<string, StatusClass>();
  for (const item of items) seen.set(item.status, item.statusClass);
  return [...seen.entries()]
    .map(([status, statusClass]) => ({status, statusClass}))
    .sort(
      (a, b) =>
        CLASS_ORDER[a.statusClass] - CLASS_ORDER[b.statusClass] ||
        a.status.localeCompare(b.status, 'de'),
    );
}

function Rows({
  items,
  selectedId,
  onSelect,
  onCopy,
}: {
  items: Item[];
  selectedId: number | null;
  onSelect: (id: number) => void;
  onCopy: (id: number) => void;
}) {
  const groups = statusList(items)
    .map(group => ({...group, items: items.filter(i => i.status === group.status)}))
    .filter(group => group.items.length > 0);

  if (groups.length === 0) {
    return (
      <EmptyState
        title="Keine passenden Work Items"
        description="Filter anpassen oder Suche leeren."
        icon={<Icon icon={DocumentTextIcon} size="lg" />}
      />
    );
  }

  return (
    <VStack gap={0}>
      {groups.map(group => (
        <VStack gap={0} key={group.status}>
          <HStack gap={2} vAlign="center" style={styles.groupHeader}>
            <Text type="label" color="secondary">
              {group.status}
            </Text>
            <Text type="supporting" color="secondary">
              {group.items.length}
            </Text>
          </HStack>
          <List density="compact" hasDividers>
            {group.items.map(item => (
              <ListItem
                key={item.id}
                label={item.title}
                description={`${item.id} · ${item.assignee}`}
                startContent={
                  <StatusDot variant={STATUS_DOT[item.statusClass]} label={item.status} />
                }
                endContent={
                  <HStack gap={2} vAlign="center">
                    <Token size="sm" color="gray" label={item.doku} />
                    <IconButton
                      label={`ID ${item.id} kopieren`}
                      tooltip="ID kopieren"
                      icon={<Icon icon={ClipboardDocumentIcon} />}
                      variant="ghost"
                      size="sm"
                      onClick={e => {
                        e.stopPropagation();
                        onCopy(item.id);
                      }}
                    />
                  </HStack>
                }
                onClick={() => onSelect(item.id)}
                isSelected={item.id === selectedId}
              />
            ))}
          </List>
        </VStack>
      ))}
    </VStack>
  );
}

function Inspector({
  detail,
  draft,
  isDirty,
  busy,
  onChange,
  onAction,
  onCopyText,
  style,
}: {
  detail: Detail;
  draft: Record<string, string>;
  isDirty: boolean;
  busy: 'attachments' | 'export' | null;
  onChange: (key: string, value: string) => void;
  onAction: (action: 'attachments' | 'export') => void;
  onCopyText: (text: string) => void;
  style?: CSSProperties;
}) {
  const failed = /nicht|fehl/i.test(detail.notice);
  return (
    <VStack gap={4} style={style}>
      <VStack gap={2}>
        <HStack gap={2} vAlign="center" wrap="wrap">
          <StatusDot variant={STATUS_DOT[detail.statusClass]} label={detail.status} />
          <Text type="supporting" color="secondary">
            {detail.type} {detail.id}
          </Text>
          <Token size="sm" color={STATUS_TOKEN[detail.statusClass]} label={detail.status} />
          {isDirty && <Token size="sm" color="orange" label="Bearbeitet" />}
        </HStack>
        <Heading level={2}>{detail.title}</Heading>
      </VStack>

      <HStack gap={2} wrap="wrap">
        <Button
          label="Anhänge laden"
          variant="secondary"
          size="sm"
          isDisabled={!detail.canExport || busy !== null}
          isLoading={busy === 'attachments'}
          onClick={() => onAction('attachments')}
        />
        <Button
          label="Als Markdown exportieren"
          size="sm"
          isDisabled={!detail.canExport || busy !== null}
          isLoading={busy === 'export'}
          onClick={() => onAction('export')}
        />
        {detail.url && (
          <Button label="Azure öffnen" variant="secondary" size="sm" href={detail.url} target="_blank" rel="noopener noreferrer" />
        )}
      </HStack>

      {!detail.canExport && (
        <Banner
          status="info"
          title="Export nicht freigegeben"
          description="In der Policy fehlt [azdevops] export_ordner (oder die Abteilungsfreigabe). Nichts wird abgerufen oder gespeichert."
          collapsible={false}
        />
      )}
      {detail.notice && (
        <Banner status={failed ? 'warning' : 'success'} title={detail.notice} collapsible={false} />
      )}
      {detail.canExport && detail.target && (
        <Text type="supporting" color="secondary">
          Export-Ziel: {detail.target} (nur neu, nichts wird überschrieben)
        </Text>
      )}

      <Divider />

      <MetadataList columns="single" label={{position: 'start', width: 112}}>
        <MetadataListItem label="Doku-Status">
          <Text type="body">{detail.doku}</Text>
        </MetadataListItem>
        <MetadataListItem label="Zugewiesen">
          <HStack gap={2} vAlign="center">
            <Avatar name={detail.assignee} size="xsm" />
            <Text type="body">{detail.assignee}</Text>
          </HStack>
        </MetadataListItem>
        <MetadataListItem label="Tags">
          <Text type="body">{detail.tags || 'Keine'}</Text>
        </MetadataListItem>
      </MetadataList>

      {detail.files !== null && (
        <>
          <Divider />
          <VStack gap={1}>
            <Heading level={3}>📎 Anhänge</Heading>
            {detail.files.length === 0 ? (
              <Text type="supporting" color="secondary">Keine Anhänge am Item.</Text>
            ) : (
              detail.files.map(f => (
                <Text type="body" key={f.name}>
                  {f.name}: <strong>{f.status}</strong>
                  {f.detail ? ` (${f.detail})` : ''}
                  {f.path ? ` · ${f.path}` : ''}
                </Text>
              ))
            )}
          </VStack>
        </>
      )}

      {detail.commands.length > 0 && (
        <>
          <Divider />
          <VStack gap={2}>
            <Heading level={3}>Auswertung starten</Heading>
            <Text type="supporting" color="secondary">
              In Copilot den Befehl einfügen. Die Auswertung fragt vor der Fluid-Topics-Suche nach deiner Bestätigung.
            </Text>
            {detail.commands.map(c => (
              <HStack gap={2} vAlign="center" key={c.id}>
                <StackItem size="fill">
                  <VStack gap={0}>
                    <Text type="supporting" color="secondary">{c.label}</Text>
                    <Text type="body" style={styles.pre}>{c.text}</Text>
                  </VStack>
                </StackItem>
                <IconButton
                  label={`${c.label} kopieren`}
                  tooltip="Kopieren"
                  icon={<Icon icon={ClipboardDocumentIcon} />}
                  variant="ghost"
                  size="sm"
                  onClick={() => onCopyText(c.text)}
                />
              </HStack>
            ))}
          </VStack>
        </>
      )}

      <Divider />

      {detail.sections.map(section => (
        <VStack gap={1} key={section.key}>
          <Heading level={3}>{section.title}</Heading>
          <Text type="supporting" color="secondary">{section.hint}</Text>
          {section.key === 'todos' && (
            <VStack gap={0}>
              {detail.standardTodos.map(t => (
                <Text type="supporting" color="secondary" key={t}>☐ {t}</Text>
              ))}
            </VStack>
          )}
          <TextArea
            label={section.title}
            isLabelHidden
            isReadOnly={!detail.canExport}
            value={draft[section.key] ?? section.value}
            onChange={v => onChange(section.key, v)}
          />
        </VStack>
      ))}

      <Divider />

      <Collapsible defaultIsOpen={false} trigger={<Text type="label">Originalquellen aus Azure</Text>}>
        <VStack gap={3}>
          {detail.originals.map(o => (
            <VStack gap={1} key={o.source}>
              <Heading level={4}>{o.label}</Heading>
              <Text type="supporting" color="secondary">Quelle: {o.source}</Text>
              <Text type="body" style={styles.pre}>{o.text}</Text>
            </VStack>
          ))}
          <VStack gap={1}>
            <Heading level={4}>Verlauf (letzte Ereignisse)</Heading>
            <Text type="body" style={styles.pre}>
              {detail.history === null
                ? 'Abruf des Verlaufs fehlgeschlagen.'
                : detail.history || 'Keine Ereignisse vorhanden.'}
            </Text>
          </VStack>
          <VStack gap={1}>
            <Heading level={4}>Additional Info</Heading>
            {detail.additional === null ? (
              <Text type="body">Abruf fehlgeschlagen oder Additional-Info-Reiter nicht verfügbar.</Text>
            ) : detail.additional.length === 0 ? (
              <Text type="body">Keine befüllten Felder.</Text>
            ) : (
              detail.additional.map(row => (
                <VStack gap={0} key={row.field}>
                  <Text type="supporting" color="secondary">{row.label} ({row.field})</Text>
                  <Text type="body" style={styles.pre}>{row.value}</Text>
                </VStack>
              ))
            )}
          </VStack>
        </VStack>
      </Collapsible>
    </VStack>
  );
}

export default function Console({
  mode,
  onModeChange,
}: {
  mode: 'light' | 'dark';
  onModeChange: (mode: 'light' | 'dark') => void;
}) {
  const showToast = useToast();
  const toast = useCallback(
    (body: string, uniqueID: string) => showToast({body, uniqueID}),
    [showToast],
  );
  const [overview, setOverview] = useState<Overview | null>(null);
  const [error, setError] = useState('');
  const [detail, setDetail] = useState<Detail | null>(null);
  const [detailError, setDetailError] = useState('');
  const [busy, setBusy] = useState<'attachments' | 'export' | null>(null);
  const [drafts, setDrafts] = useState<Record<number, Record<string, string>>>({});
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const [filters, setFilters] = useState<PowerSearchFilter[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const selectedRef = useRef<number | null>(null);
  selectedRef.current = selectedId;
  const {config, applyFilters} = usePowerSearchConfig(fieldDefs, 'Work Items');
  const isNarrow = useMediaQuery('(max-width: 1024px)');

  // Übersicht laden und alle 5 Minuten erneuern (wie die alte Seite).
  useEffect(() => {
    const load = () =>
      loadOverview().then(
        data => {
          setOverview(data);
          setError('');
        },
        (e: Error) => setError(e.message),
      );
    void load();
    const timer = setInterval(() => void load(), 300_000);
    return () => clearInterval(timer);
  }, []);

  const items = useMemo(() => overview?.items ?? [], [overview]);

  const visible = useMemo(() => {
    const searched = applyFilters(filters, items);
    return statusFilter === 'all' ? searched : searched.filter(i => i.status === statusFilter);
  }, [filters, applyFilters, statusFilter, items]);

  // Reihenfolge wie angezeigt (nach Status gruppiert) für die Pfeiltasten.
  const ordered = useMemo(
    () => statusList(visible).flatMap(g => visible.filter(i => i.status === g.status)),
    [visible],
  );

  // Gewähltes Item muss sichtbar sein; sonst das erste sichtbare wählen.
  useEffect(() => {
    if (ordered.length > 0 && !ordered.some(i => i.id === selectedId)) {
      setSelectedId(ordered[0].id);
    }
  }, [ordered, selectedId]);

  useEffect(() => {
    if (selectedId === null) return;
    let cancelled = false;
    setDetail(null);
    setDetailError('');
    loadDetail(selectedId).then(
      d => !cancelled && setDetail(d),
      (e: Error) => !cancelled && setDetailError(e.message),
    );
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (/^(INPUT|TEXTAREA)$/.test(el.tagName) || el.isContentEditable) return;
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
      e.preventDefault();
      const i = ordered.findIndex(item => item.id === selectedId);
      const next = ordered[Math.min(ordered.length - 1, Math.max(0, i + (e.key === 'ArrowDown' ? 1 : -1)))];
      if (next) setSelectedId(next.id);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [ordered, selectedId]);

  const copy = (text: string, label: string) => {
    void navigator.clipboard?.writeText(text).catch(() => undefined);
    toast(`${label} kopiert`, `copy-${text}`);
  };

  const act = async (action: 'attachments' | 'export') => {
    if (!detail || !overview) return;
    const id = detail.id;
    const values = Object.fromEntries(
      detail.sections.map(s => [s.key, drafts[id]?.[s.key] ?? s.value]),
    );
    setBusy(action);
    try {
      const next = await runAction(id, action, overview.csrf, values);
      if (selectedRef.current === id) setDetail(next);
      setDrafts(({[id]: _gone, ...rest}) => rest);
    } catch (e) {
      toast((e as Error).message, `err-${action}`);
    } finally {
      setBusy(null);
    }
  };

  const selectItem = (id: number) => {
    setSelectedId(id);
    if (isNarrow) setIsSheetOpen(true);
  };

  const statuses = statusList(items);
  const count = (status: string) => items.filter(i => i.status === status).length;

  const inspector = detail ? (
    <Inspector
      detail={detail}
      draft={drafts[detail.id] ?? {}}
      isDirty={drafts[detail.id] !== undefined}
      busy={busy}
      onChange={(key, value) =>
        setDrafts(d => ({...d, [detail.id]: {...(d[detail.id] ?? {}), [key]: value}}))
      }
      onAction={act}
      onCopyText={text => copy(text, 'Text')}
      style={isNarrow ? undefined : styles.inspector}
    />
  ) : detailError ? (
    <EmptyState title="Details nicht verfügbar" description={detailError} icon={<Icon icon={DocumentTextIcon} size="lg" />} isCompact />
  ) : (
    <VStack gap={2} hAlign="center" style={styles.inspector}>
      <Spinner aria-label="Details werden geladen" label="Details werden geladen …" />
    </VStack>
  );

  const topBar = (
    <HStack gap={3} vAlign="center" style={styles.topBar}>
      <Avatar name="Synapse" shape="rounded" size="sm" tooltip={false} />
      <StackItem size="fill">
        <HStack gap={3} vAlign="center" wrap="wrap">
          <Breadcrumbs variant="supporting" label="Pfad">
            <BreadcrumbItem>{overview?.department ?? 'Work Items'}</BreadcrumbItem>
            <BreadcrumbItem isCurrent>Work Items</BreadcrumbItem>
          </Breadcrumbs>
          {overview && (
            <Text type="supporting" color="secondary">Stand: {overview.updated}</Text>
          )}
        </HStack>
      </StackItem>
      <HStack gap={1} vAlign="center" wrap="wrap">
        <Button
          label={`Alle ${items.length}`}
          size="sm"
          variant={statusFilter === 'all' ? 'primary' : 'ghost'}
          onClick={() => setStatusFilter('all')}
        />
        {statuses.map(({status}) => (
          <Button
            key={status}
            label={`${status} ${count(status)}`}
            size="sm"
            variant={statusFilter === status ? 'primary' : 'ghost'}
            onClick={() => setStatusFilter(statusFilter === status ? 'all' : status)}
          />
        ))}
      </HStack>
      <IconButton
        label={mode === 'light' ? 'Dunkel umschalten' : 'Hell umschalten'}
        tooltip={mode === 'light' ? 'Dunkel' : 'Hell'}
        icon={<Icon icon={mode === 'light' ? MoonIcon : SunIcon} />}
        variant="ghost"
        onClick={() => onModeChange(mode === 'light' ? 'dark' : 'light')}
      />
    </HStack>
  );

  const list = (
    <VStack gap={0} style={styles.listPanel}>
      <HStack style={styles.searchRow}>
        <StackItem size="fill">
          <PowerSearch
            config={config}
            filters={filters}
            onChange={f => setFilters([...f])}
            placeholder="Work Items suchen ..."
            resultCount={visible.length}
          />
        </StackItem>
      </HStack>
      <StackItem size="fill" style={styles.rows}>
        {error ? (
          <EmptyState
            title="Anzeige nicht verfügbar"
            description={error}
            icon={<Icon icon={DocumentTextIcon} size="lg" />}
          />
        ) : overview === null ? (
          <VStack gap={2} hAlign="center" style={styles.inspector}>
            <Spinner aria-label="Work Items werden geladen" label="Work Items werden geladen …" />
          </VStack>
        ) : (
          <Rows
            items={visible}
            selectedId={isNarrow && !isSheetOpen ? null : selectedId}
            onSelect={selectItem}
            onCopy={id => copy(String(id), `ID ${id}`)}
          />
        )}
      </StackItem>
    </VStack>
  );

  return (
    <Layout
      height="fill"
      header={<LayoutHeader hasDivider={false} padding={0}>{topBar}</LayoutHeader>}
      content={
        <LayoutContent role="main" padding={0}>
          <HStack gap={3} style={{...styles.body, height: '100%'}}>
            <StackItem size="fill" style={{minHeight: 0, height: '100%'}}>
              {list}
            </StackItem>
            {!isNarrow && (
              <VStack role="complementary" aria-label="Work-Item-Details" style={styles.inspectorPanel}>
                {selectedId === null ? (
                  <EmptyState
                    title="Kein Work Item gewählt"
                    description="Wähle eine Zeile, um die Abschnitte zu sehen."
                    icon={<Icon icon={DocumentTextIcon} size="lg" />}
                    isCompact
                  />
                ) : (
                  inspector
                )}
              </VStack>
            )}
          </HStack>
          {isNarrow && selectedId !== null && (
            <BottomSheet
              isOpen={isSheetOpen}
              onOpenChange={setIsSheetOpen}
              label={detail?.title ?? 'Work-Item-Details'}
              padding={4}>
              {inspector}
            </BottomSheet>
          )}
        </LayoutContent>
      }
    />
  );
}
