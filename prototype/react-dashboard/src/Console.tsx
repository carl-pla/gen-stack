// Copyright (c) Meta Platforms, Inc. and affiliates.

'use client';

/**
 * Work-Item-Übersicht — Canvas-Look (grauer Grund, weiße Panels, Top-Bar).
 *
 * Frame-first layout (see `npx @astryxdesign/cli docs layout`), distilled from
 * product-scale apps built with the design system:
 *
 *   Frame: header | grouped incident rows (fill) | inspector 380 (resizable)
 *
 * Responsive contract:
 *   > 1024px  header | rows | inspector 380
 *   <= 1024px inspector hidden; rows keep full width, and choosing a row
 *             opens its details in a bottom sheet
 *
 * Container policy (tracker archetype): dense data renders as rows —
 * edge-to-edge lists grouped by status, zero cards. Status is carried by
 * StatusDot (severity) and Token (state), not decorative badges.
 */

import {useEffect, useMemo, useState, type CSSProperties} from 'react';

import {ITEMS, SECTION_TITLES} from './data';

import {
  HStack,
  Layout,
  LayoutContent,
  LayoutHeader,
  StackItem,
  VStack,
} from '@astryxdesign/core/Layout';
import {Avatar} from '@astryxdesign/core/Avatar';
import {Breadcrumbs, BreadcrumbItem} from '@astryxdesign/core/Breadcrumbs';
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
import {StatusDot} from '@astryxdesign/core/StatusDot';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Timestamp} from '@astryxdesign/core/Timestamp';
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
};

type Status = 'Active' | 'Blocked' | 'Resolved';

interface Incident extends Record<string, unknown> {
  id: string;
  title: string;
  typ: string;
  status: Status;
  doku: string;
  zugewiesen: string;
  changed: string;
  url: string;
  sections: string[];
}

const INCIDENTS: Incident[] = ITEMS;

const STATUS_ORDER: Status[] = ['Active', 'Blocked', 'Resolved'];
const STATUS_TOKEN_COLOR: Record<Status, 'blue' | 'red' | 'green'> = {
  Active: 'blue',
  Blocked: 'red',
  Resolved: 'green',
};
const STATUS_DOT: Record<Status, 'info' | 'error' | 'success'> = {
  Active: 'info',
  Blocked: 'error',
  Resolved: 'success',
};
const STATUS_VALUES = STATUS_ORDER.map(v => ({value: v, label: v}));

const fieldDefs = [
  {key: 'title', type: 'string', label: 'Titel'},
  {key: 'status', type: 'enum', label: 'TFS-Status', enumValues: STATUS_VALUES},
  {key: 'doku', type: 'string', label: 'Doku-Status'},
  {key: 'zugewiesen', type: 'string', label: 'Zugewiesen'},
] as const;

function IncidentRows({
  incidents,
  selectedId,
  onSelect,
  onCopy,
}: {
  incidents: Incident[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onCopy: (incident: Incident) => void;
}) {
  const groups = STATUS_ORDER.map(status => ({
    status,
    items: incidents.filter(incident => incident.status === status),
  })).filter(group => group.items.length > 0);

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
            {group.items.map(incident => (
              <ListItem
                key={incident.id}
                label={incident.title}
                description={`${incident.id} · ${incident.typ} · ${incident.zugewiesen}`}
                startContent={
                  <StatusDot
                    variant={STATUS_DOT[incident.status]}
                    label={incident.status}
                  />
                }
                endContent={
                  <HStack gap={2} vAlign="center">
                    <Token size="sm" color="gray" label={incident.doku} />
                    <Timestamp
                      value={incident.changed}
                      format="date_time"
                      color="secondary"
                    />
                    <IconButton
                      label={`ID ${incident.id} kopieren`}
                      tooltip="ID kopieren"
                      icon={<Icon icon={ClipboardDocumentIcon} />}
                      variant="ghost"
                      size="sm"
                      onClick={e => {
                        e.stopPropagation();
                        onCopy(incident);
                      }}
                    />
                  </HStack>
                }
                onClick={() => onSelect(incident.id)}
                isSelected={incident.id === selectedId}
              />
            ))}
          </List>
        </VStack>
      ))}
    </VStack>
  );
}

function IncidentInspector({
  incident,
  onExport,
  onSave,
  style,
}: {
  incident: Incident;
  onExport: (incident: Incident) => void;
  onSave: (incident: Incident) => void;
  style?: CSSProperties;
}) {
  const [drafts, setDrafts] = useState<Record<string, string[]>>({});
  const [saved, setSaved] = useState<Record<string, string[]>>({});
  const draft = drafts[incident.id];
  const values = draft ?? saved[incident.id] ?? incident.sections;
  const isDirty = draft !== undefined;

  const save = () => {
    setSaved({...saved, [incident.id]: values});
    const {[incident.id]: _gone, ...rest} = drafts;
    setDrafts(rest);
    onSave(incident);
  };

  return (
    <VStack gap={4} style={style}>
      <VStack gap={2}>
        <HStack gap={2} vAlign="center">
          <StatusDot
            variant={STATUS_DOT[incident.status]}
            label={incident.status}
          />
          <Text type="supporting" color="secondary">
            {incident.typ} {incident.id}
          </Text>
          <Token
            size="sm"
            color={STATUS_TOKEN_COLOR[incident.status]}
            label={incident.status}
          />
          {isDirty && <Token size="sm" color="orange" label="Ungespeichert" />}
        </HStack>
        <Heading level={2}>{incident.title}</Heading>
      </VStack>

      <HStack gap={2}>
        <Button label="Speichern" size="sm" isDisabled={!isDirty} onClick={save} />
        <Button
          label="Als Markdown exportieren"
          variant="secondary"
          size="sm"
          onClick={() => onExport(incident)}
        />
        <Button label="Azure öffnen" variant="secondary" size="sm" href={incident.url} />
      </HStack>

      <Divider />

      <MetadataList columns="single" label={{position: 'start', width: 112}}>
        <MetadataListItem label="Doku-Status">
          <Text type="body">{incident.doku}</Text>
        </MetadataListItem>
        <MetadataListItem label="Zugewiesen">
          <HStack gap={2} vAlign="center">
            <Avatar name={incident.zugewiesen} size="xsm" />
            <Text type="body">{incident.zugewiesen}</Text>
          </HStack>
        </MetadataListItem>
        <MetadataListItem label="Geändert">
          <Timestamp value={incident.changed} format="date_time" />
        </MetadataListItem>
      </MetadataList>

      <Divider />

      {SECTION_TITLES.map(([title, hint], i) => (
        <VStack gap={1} key={title}>
          <Heading level={3}>{title}</Heading>
          <Text type="supporting" color="secondary">
            {hint}
          </Text>
          <TextArea
            label={title}
            isLabelHidden
            value={values[i]}
            onChange={v =>
              setDrafts({
                ...drafts,
                [incident.id]: values.map((x, j) => (j === i ? v : x)),
              })
            }
          />
        </VStack>
      ))}
    </VStack>
  );
}

export default function IncidentConsolePage({
  mode,
  onModeChange,
}: {
  mode: 'light' | 'dark';
  onModeChange: (mode: 'light' | 'dark') => void;
}) {
  const [incidents] = useState(INCIDENTS);
  const [statusFilter, setStatusFilter] = useState<'all' | Status>('all');
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const showToast = useToast();
  const [filters, setFilters] = useState<PowerSearchFilter[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(INCIDENTS[0].id);
  const {config, applyFilters} = usePowerSearchConfig(fieldDefs, 'Work Items');

  const isNarrow = useMediaQuery('(max-width: 1024px)');

  const visible = useMemo(() => {
    const searched = applyFilters(filters, incidents);
    return statusFilter === 'all'
      ? searched
      : searched.filter(incident => incident.status === statusFilter);
  }, [filters, applyFilters, statusFilter, incidents]);

  // Reihenfolge wie angezeigt (nach Status gruppiert) für die Pfeiltasten.
  const ordered = useMemo(
    () =>
      STATUS_ORDER.flatMap(s => visible.filter(incident => incident.status === s)),
    [visible],
  );

  const selected =
    incidents.find(incident => incident.id === selectedId) ?? null;

  const [wasNarrow, setWasNarrow] = useState(isNarrow);
  if (wasNarrow !== isNarrow) {
    setWasNarrow(isNarrow);
    if (!isNarrow) {
      setIsSheetOpen(false);
    }
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (/^(INPUT|TEXTAREA)$/.test(el.tagName) || el.isContentEditable) return;
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
      e.preventDefault();
      const i = ordered.findIndex(incident => incident.id === selectedId);
      const next = ordered[Math.min(ordered.length - 1, Math.max(0, i + (e.key === 'ArrowDown' ? 1 : -1)))];
      if (next) setSelectedId(next.id);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [ordered, selectedId]);

  const counts = (s: Status) => incidents.filter(i => i.status === s).length;

  const toast = (body: string, uniqueID: string) => showToast({body, uniqueID});
  const exportItem = (incident: Incident) =>
    // Prototyp: hier käme der Aufruf des Python-Exports.
    toast(`Prototyp: Export von ${incident.id} würde hier starten`, `export-${incident.id}`);
  const saveItem = (incident: Incident) =>
    toast(`${incident.id} gespeichert (Prototyp)`, `save-${incident.id}`);
  const copyId = (incident: Incident) => {
    void navigator.clipboard?.writeText(incident.id).catch(() => undefined);
    toast(`ID ${incident.id} kopiert`, `copy-${incident.id}`);
  };

  const selectIncident = (id: string) => {
    setSelectedId(id);
    if (isNarrow) {
      setIsSheetOpen(true);
    }
  };

  const inspector = selected ? (
    <IncidentInspector
      incident={selected}
      onExport={exportItem}
      onSave={saveItem}
      style={isNarrow ? undefined : styles.inspector}
    />
  ) : null;

  const topBar = (
    <HStack gap={3} vAlign="center" style={styles.topBar}>
      <Avatar name="Synapse" shape="rounded" size="sm" tooltip={false} />
      <StackItem size="fill">
        <Breadcrumbs variant="supporting" label="Pfad">
          <BreadcrumbItem>DI AUT SP SYS IM 4</BreadcrumbItem>
          <BreadcrumbItem isCurrent>Work Items</BreadcrumbItem>
        </Breadcrumbs>
      </StackItem>
      <HStack gap={1} vAlign="center" wrap="wrap">
        <Button
          label={`Alle ${incidents.length}`}
          size="sm"
          variant={statusFilter === 'all' ? 'primary' : 'ghost'}
          onClick={() => setStatusFilter('all')}
        />
        {STATUS_ORDER.map(s => (
          <Button
            key={s}
            label={`${s} ${counts(s)}`}
            size="sm"
            variant={statusFilter === s ? 'primary' : 'ghost'}
            onClick={() => setStatusFilter(statusFilter === s ? 'all' : s)}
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
      <Avatar
        name="Carl Placek"
        size="sm"
        onClick={() => toast('Profil (Prototyp)', 'profile')}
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
            onChange={newFilters => setFilters([...newFilters])}
            placeholder="Work Items suchen ..."
            resultCount={visible.length}
          />
        </StackItem>
      </HStack>
      <StackItem size="fill" style={styles.rows}>
        <IncidentRows
          incidents={visible}
          selectedId={isNarrow && !isSheetOpen ? null : (selected?.id ?? null)}
          onSelect={selectIncident}
          onCopy={copyId}
        />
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
                {inspector ?? (
                  <EmptyState
                    title="Kein Work Item gewählt"
                    description="Wähle eine Zeile, um die Abschnitte zu sehen."
                    icon={<Icon icon={DocumentTextIcon} size="lg" />}
                    isCompact
                  />
                )}
              </VStack>
            )}
          </HStack>
          {isNarrow && selected && (
            <BottomSheet
              isOpen={isSheetOpen}
              onOpenChange={setIsSheetOpen}
              label={selected.title}
              padding={4}>
              {inspector}
            </BottomSheet>
          )}
        </LayoutContent>
      }
    />
  );
}
