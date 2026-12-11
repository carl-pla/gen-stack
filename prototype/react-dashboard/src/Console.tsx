// Copyright (c) Meta Platforms, Inc. and affiliates.

'use client';

/**
 * Incident Console — an on-call incident response tool.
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

import {useMemo, useState, type CSSProperties} from 'react';

import {ITEMS, SECTION_TITLES} from './data';

import {
  HStack,
  Layout,
  LayoutContent,
  LayoutHeader,
  StackItem,
  VStack,
} from '@astryxdesign/core/Layout';
import {ResizeHandle, useResizable} from '@astryxdesign/core/Resizable';
import {LayoutPanel} from '@astryxdesign/core/Layout';
import {Heading, Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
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
import {
  SegmentedControl,
  SegmentedControlItem,
} from '@astryxdesign/core/SegmentedControl';
import {StatusDot} from '@astryxdesign/core/StatusDot';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Timestamp} from '@astryxdesign/core/Timestamp';
import {Token} from '@astryxdesign/core/Token';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {BottomSheet} from '@astryxdesign/core/BottomSheet';
import {useToast} from '@astryxdesign/core/Toast';
import {
  DocumentTextIcon,
} from '@heroicons/react/24/outline';

const styles: Record<string, CSSProperties> = {
  contentFill: {height: '100%', minHeight: 0},
  searchRow: {padding: 'var(--spacing-3)'},
  groupHeader: {
    padding: 'var(--spacing-2) var(--spacing-3)',
    backgroundColor: 'var(--color-background-muted)',
  },
  rows: {overflowY: 'auto', minHeight: 0},
  inspector: {padding: 'var(--spacing-4)', height: '100%', overflowY: 'auto'},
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
const STATUS_LABEL: Record<Status, string> = {
  Active: 'Active',
  Blocked: 'Blocked',
  Resolved: 'Resolved',
};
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
}: {
  incidents: Incident[];
  selectedId: string | null;
  onSelect: (id: string) => void;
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
              {STATUS_LABEL[group.status]}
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
                  <HStack gap={3} vAlign="center">
                    <Token size="sm" color="gray" label={incident.doku} />
                    <Timestamp
                      value={incident.changed}
                      format="date_time"
                      color="secondary"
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
  style,
}: {
  incident: Incident;
  onExport: (incident: Incident) => void;
  style?: CSSProperties;
}) {
  const [texts, setTexts] = useState<Record<string, string[]>>({});
  const values = texts[incident.id] ?? incident.sections;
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
            label={STATUS_LABEL[incident.status]}
          />
        </HStack>
        <Heading level={2}>{incident.title}</Heading>
      </VStack>

      <HStack gap={2}>
        <Button
          label="Als Markdown exportieren"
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
          <Text type="body">{incident.zugewiesen}</Text>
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
            value={values[i]}
            onChange={v =>
              setTexts({
                ...texts,
                [incident.id]: values.map((x, j) => (j === i ? v : x)),
              })
            }
          />
        </VStack>
      ))}
    </VStack>
  );
}

export default function IncidentConsolePage() {
  const [incidents] = useState(INCIDENTS);
  const [statusFilter, setStatusFilter] = useState('all');
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const showToast = useToast();
  const [filters, setFilters] = useState<PowerSearchFilter[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(INCIDENTS[0].id);
  const {config, applyFilters} = usePowerSearchConfig(fieldDefs, 'Work Items');

  const isNarrow = useMediaQuery('(max-width: 1024px)');
  const inspectorPanel = useResizable({
    defaultSize: 480,
    minSize: 360,
    maxSize: 720,
  });

  const visible = useMemo(() => {
    const searched = applyFilters(filters, incidents);
    return statusFilter === 'all'
      ? searched
      : searched.filter(incident => incident.status === statusFilter);
  }, [filters, applyFilters, statusFilter, incidents]);

  const selected =
    incidents.find(incident => incident.id === selectedId) ?? null;

  const [wasNarrow, setWasNarrow] = useState(isNarrow);
  if (wasNarrow !== isNarrow) {
    setWasNarrow(isNarrow);
    if (!isNarrow) {
      setIsSheetOpen(false);
    }
  }

  const activeCount = incidents.filter(i => i.status === 'Active').length;

  const exportItem = (incident: Incident) =>
    // Prototyp: hier käme der Aufruf des Python-Exports.
    showToast({
      body: `Prototyp: Export von ${incident.id} würde hier starten`,
      uniqueID: `export-${incident.id}`,
    });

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
      style={isNarrow ? undefined : styles.inspector}
    />
  ) : null;

  return (
    <Layout
      height="fill"
      header={
        <LayoutHeader hasDivider>
          <HStack gap={3} vAlign="center" wrap="wrap">
            <StackItem size="fill">
              <HStack gap={2} vAlign="center">
                <Heading level={1}>Work-Item-Übersicht</Heading>
                <Text type="supporting" color="secondary">
                  DI AUT SP SYS IM 4 · {activeCount} Active · Stand 11.12.2026 09:30
                </Text>
              </HStack>
            </StackItem>
            <SegmentedControl
              label="Nach Status filtern"
              value={statusFilter}
              onChange={setStatusFilter}
              size="sm">
              <SegmentedControlItem label="Alle" value="all" />
              <SegmentedControlItem label="Active" value="Active" />
              <SegmentedControlItem label="Blocked" value="Blocked" />
              <SegmentedControlItem label="Resolved" value="Resolved" />
            </SegmentedControl>
          </HStack>
        </LayoutHeader>
      }
      content={
        <LayoutContent role="main" padding={0}>
          <VStack gap={0} style={styles.contentFill}>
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
                selectedId={
                  isNarrow && !isSheetOpen ? null : (selected?.id ?? null)
                }
                onSelect={selectIncident}
              />
            </StackItem>
          </VStack>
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
      end={
        isNarrow ? undefined : (
          <>
            <ResizeHandle
              direction="horizontal"
              hasDivider
              isAlwaysVisible={false}
              resizable={inspectorPanel.props}
              label="Details-Bereich ziehen"
            />
            <LayoutPanel
              width={inspectorPanel.size}
              padding={0}
              role="complementary"
              label="Work-Item-Details">
              {inspector ?? (
                <EmptyState
                  title="Kein Work Item gewählt"
                  description="Wähle eine Zeile, um die Abschnitte zu sehen."
                  icon={<Icon icon={DocumentTextIcon} size="lg" />}
                  isCompact
                />
              )}
            </LayoutPanel>
          </>
        )
      }
    />
  );
}
