import { useEffect, useState } from "react";
import {
  Alert,
  Card,
  Input,
  Layout,
  Select,
  Skeleton,
  Space,
  Statistic,
  Table,
  Tabs,
  Tag,
  Typography,
} from "antd";

import { loadGarden } from "../services/garden.service";


const stateColors = {
  active: "volcano",
  suspected: "gold",
  resolved: "green",
  not_observed: "default",
  unknown: "default",
};

const columns = {
  roses: [
    { title: "Rose", dataIndex: "variety", sorter: (a, b) => a.variety.localeCompare(b.variety) },
    { title: "Breeder", dataIndex: "breeder", responsive: ["md"] },
    { title: "Location", dataIndex: "location" },
    { title: "Planted", dataIndex: "planting_year", responsive: ["sm"] },
    { title: "ARS", dataIndex: "ARS_rating", render: (value) => value?.toFixed(1) ?? "-" },
    { title: "Observations", dataIndex: "disease_count", align: "right" },
  ],
  diseases: [
    { title: "Condition", dataIndex: "disease_name" },
    { title: "Rose", dataIndex: "rose_name" },
    { title: "Observed", dataIndex: "observation_date", responsive: ["sm"] },
    {
      title: "State",
      dataIndex: "state",
      render: (value) => <Tag color={stateColors[value]}>{value.replaceAll("_", " ")}</Tag>,
    },
    { title: "Severity", dataIndex: "severity", responsive: ["md"] },
  ],
  amendments: [
    { title: "Action", dataIndex: "action" },
    { title: "Rose", dataIndex: "rose_name" },
    { title: "Due", dataIndex: "due_date" },
    {
      title: "Status",
      dataIndex: "completed",
      render: (value) => <Tag color={value ? "green" : "blue"}>{value ? "completed" : "planned"}</Tag>,
    },
  ],
};

const HomePage = () => {
  const [garden, setGarden] = useState(null);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("all");

  useEffect(() => {
    loadGarden().then(setGarden).catch((loadError) => setError(loadError.message));
  }, []);

  if (error) {
    return <Layout className="garden-shell"><Alert type="error" message={error} showIcon /></Layout>;
  }
  if (!garden) {
    return <Layout className="garden-shell"><Skeleton active paragraph={{ rows: 8 }} /></Layout>;
  }

  const roseNames = Object.fromEntries(garden.roses.map((rose) => [rose.identifier, rose.variety]));
  const matches = (value) => value.toLowerCase().includes(query.toLowerCase());
  const roses = garden.roses.filter(
    (rose) => (location === "all" || rose.location === location) && matches(`${rose.variety} ${rose.breeder} ${rose.color}`),
  );
  const diseases = garden.diseases
    .map((item) => ({ ...item, rose_name: roseNames[item.rose_identifier] }))
    .filter((item) => matches(`${item.disease_name} ${item.rose_name} ${item.state}`));
  const amendments = garden.amendments
    .map((item) => ({ ...item, rose_name: roseNames[item.rose_identifier] }))
    .filter((item) => matches(`${item.action} ${item.rose_name}`));
  const openObservations = garden.diseases.filter((item) => ["active", "suspected"].includes(item.state)).length;
  const plannedActions = garden.amendments.filter((item) => !item.completed).length;

  return (
    <Layout className="garden-shell">
      <header className="garden-header">
        <div>
          <Typography.Text className="garden-kicker">Schema-driven field notes</Typography.Text>
          <Typography.Title>Rose Garden Registry</Typography.Title>
          <Typography.Paragraph>
            Linked plant, health, and care records generated from table-first definitions.
          </Typography.Paragraph>
        </div>
        <Tag className="source-tag">{garden.source}</Tag>
      </header>

      <section className="stat-grid" aria-label="Garden summary">
        <Card><Statistic title="Roses" value={garden.roses.length} /></Card>
        <Card><Statistic title="Open observations" value={openObservations} /></Card>
        <Card><Statistic title="Planned actions" value={plannedActions} /></Card>
        <Card><Statistic title="Linked records" value={garden.diseases.reduce((sum, item) => sum + item.amendment_identifiers.length, 0)} /></Card>
      </section>

      <Card className="records-card">
        <Space className="filters" wrap>
          <Input.Search
            allowClear
            placeholder="Search records"
            onChange={(event) => setQuery(event.target.value)}
          />
          <Select
            value={location}
            onChange={setLocation}
            options={[
              { value: "all", label: "All locations" },
              ...[...new Set(garden.roses.map((rose) => rose.location))].map((value) => ({ value, label: value })),
            ]}
          />
        </Space>
        <Tabs
          items={[
            { key: "roses", label: `Roses (${roses.length})`, children: <Table rowKey="identifier" columns={columns.roses} dataSource={roses} pagination={false} scroll={{ x: 620 }} /> },
            { key: "health", label: `Health (${diseases.length})`, children: <Table rowKey="identifier" columns={columns.diseases} dataSource={diseases} pagination={false} scroll={{ x: 620 }} /> },
            { key: "actions", label: `Actions (${amendments.length})`, children: <Table rowKey="identifier" columns={columns.amendments} dataSource={amendments} pagination={false} scroll={{ x: 560 }} /> },
          ]}
        />
      </Card>
    </Layout>
  );
};

export default HomePage;
