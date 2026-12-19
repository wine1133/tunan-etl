const DEMO_KEY = 'tunan-etl-demo-v3'

export const demoPromptPresets = [
  {
    label: '订单实时入仓',
    prompt: '把 MySQL 订单主库按 15 分钟增量同步到数仓，只保留有效订单，并校验订单号和金额。',
  },
  {
    label: '客户 360',
    prompt: '把企业微信客户和订单数据合成客户 360 宽表，按累计消费分层，并保证客户 ID 唯一。',
  },
  {
    label: '每日经营日报',
    prompt: '把订单数据按渠道汇总成每日经营日报，并检查 GMV 不为负数。',
  },
  {
    label: '实时行为流',
    prompt: '清洗 Kafka 用户行为事件，按 event_id 去重，修正时长字段后写入行为明细层。',
  },
]

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const iso = (hoursAgo = 0, minutesAgo = 0) => new Date(Date.now() - hoursAgo * 3600000 - minutesAgo * 60000).toISOString()
const step = (id, type, name, subtitle, config = {}) => ({ id, type, name, subtitle, config })

function makeConnectors() {
  return [
    { id: 1, name: 'MySQL · 订单主库', type: 'MySQL', category: '数据库', description: '核心交易库，包含订单、履约与退款明细。', status: 'connected', icon_key: 'database', color: '#2038F5', config: {}, last_sync_at: iso(0, 3), health_score: 98, records_synced: 18420000 },
    { id: 2, name: '抖音电商 API', type: 'REST API', category: '应用接口', description: '实时拉取抖音店铺订单、售后与商品数据。', status: 'connected', icon_key: 'api', color: '#0D1321', config: {}, last_sync_at: iso(0, 8), health_score: 96, records_synced: 6830000 },
    { id: 3, name: '飞书多维表格', type: 'Feishu', category: '协同办公', description: '同步审批、采购与运营台账。', status: 'connected', icon_key: 'sheet', color: '#13A36B', config: {}, last_sync_at: iso(0, 14), health_score: 100, records_synced: 820000 },
    { id: 4, name: '企业微信客户', type: 'WeCom', category: 'CRM', description: '客户标签、企微好友关系与跟进记录。', status: 'connected', icon_key: 'users', color: '#16A6D9', config: {}, last_sync_at: iso(0, 11), health_score: 97, records_synced: 1260000 },
    { id: 5, name: '阿里云 OSS · 财务台账', type: 'OSS', category: '对象存储', description: '账单、对账单与财务归档文件。', status: 'connected', icon_key: 'cloud', color: '#FF8A1F', config: {}, last_sync_at: iso(0, 19), health_score: 94, records_synced: 3570000 },
    { id: 6, name: 'Kafka 行为流', type: 'Kafka', category: '消息队列', description: 'App 与小程序实时埋点事件流。', status: 'connected', icon_key: 'stream', color: '#6B4EFF', config: {}, last_sync_at: iso(0, 1), health_score: 99, records_synced: 42700000 },
    { id: 7, name: 'PostgreSQL · 分析数仓', type: 'PostgreSQL', category: '数据库', description: '面向 BI 与分析的汇总数据层。', status: 'connected', icon_key: 'database', color: '#2F6FED', config: {}, last_sync_at: iso(0, 2), health_score: 99, records_synced: 9240000 },
    { id: 8, name: 'SAP ERP', type: 'SAP', category: 'ERP', description: '采购、库存与供应商主数据。', status: 'degraded', icon_key: 'cpu', color: '#5E6A80', config: {}, last_sync_at: iso(1, 2), health_score: 72, records_synced: 540000 },
    { id: 9, name: '微信支付账单', type: 'WeChat Pay', category: '支付', description: '支付流水、退款与结算对账单。', status: 'connected', icon_key: 'wallet', color: '#08A85C', config: {}, last_sync_at: iso(0, 6), health_score: 95, records_synced: 4120000 },
    { id: 10, name: '线下 CSV 台账', type: 'CSV', category: '文件', description: '手工上传的表格与台账文件，可即时预览与转换。', status: 'connected', icon_key: 'file', color: '#E14B4B', config: {}, last_sync_at: iso(0, 4), health_score: 100, records_synced: 168000 },
  ]
}

function makePipelines() {
  return [
    {
      id: 1, name: '订单履约实时同步', description: '订单主库增量抽取、语义映射、质量校验后进入订单明细层。', folder: '交易域', owner_name: '兔南管理员', status: 'online', schedule: '*/5 * * * *', schedule_enabled: true, mode: 'stream', tags: ['核心', '实时', '订单'], source_connector_id: 1, connector_name: 'MySQL · 订单主库', connector_type: 'MySQL', target_name: 'dwd_order_fulfillment', success_rate: 99.82, avg_duration_ms: 4280, last_run_at: iso(0, 13), last_run_status: 'success', updated_at: iso(0, 13), created_at: iso(336),
      steps: [
        step('source', 'source', '读取 · MySQL 订单主库', '增量 CDC · orders', { object: 'orders' }),
        step('agent-map', 'agent_map', 'Agent 语义映射', '统一 10 个业务字段命名', { mapping: { order_id: '订单号', amount: '金额', channel: '渠道' } }),
        step('filter', 'filter', '过滤无效订单', '只保留已支付 / 已发货 / 已完成', { field: 'status', op: 'in', value: ['已支付', '已发货', '已完成'] }),
        step('cast', 'cast', '金额精度修正', '统一为两位小数', { field: 'amount', to: 'decimal' }),
        step('derive', 'derive', '生成客单分桶', '按金额切分四档', { operation: 'bucket', source: 'amount', cuts: [100, 500, 1000], labels: ['低客单', '中客单', '高客单', '超高客单'] }),
        step('dedupe', 'dedupe', '订单主键去重', '按 order_id 保证微批幂等', { keys: ['order_id'] }),
        step('quality', 'quality', '质量门', '主键唯一 · 金额非负 · 渠道非空', { rules: [{ field: 'order_id', rule: 'unique' }, { field: 'amount', rule: 'min', value: 0 }] }),
        step('sink', 'sink', '写入订单明细层', 'dwd_order_fulfillment', { target: 'dwd_order_fulfillment' }),
      ],
      quality_rules: [{ field: 'order_id', rule: 'not_null', level: 'error' }, { field: 'order_id', rule: 'unique', level: 'error' }, { field: 'amount', rule: 'min', value: 0, level: 'error' }, { field: 'channel', rule: 'not_null', level: 'warn' }],
    },
    {
      id: 2, name: '抖音订单入湖', description: '拉取抖音店铺订单，映射渠道字段并写入湖仓 ADS 层。', folder: '渠道域', owner_name: '数据架构师', status: 'online', schedule: '*/15 * * * *', schedule_enabled: true, mode: 'batch', tags: ['抖音', '入湖'], source_connector_id: 2, connector_name: '抖音电商 API', connector_type: 'REST API', target_name: 'ads_douyin_orders', success_rate: 98.6, avg_duration_ms: 6720, last_run_at: iso(0, 38), last_run_status: 'success', updated_at: iso(0, 38), created_at: iso(240),
      steps: [
        step('source', 'source', '读取 · 抖音电商 API', '拉取增量订单', { object: 'orders' }),
        step('agent-map', 'agent_map', 'Agent 字段对齐', '统一订单与渠道口径', { mapping: { amount: '订单金额', channel: '来源渠道' } }),
        step('filter', 'filter', '去除取消订单', '保留已支付 / 已发货 / 已完成', { field: 'status', op: 'in', value: ['已支付', '已发货', '已完成'] }),
        step('dedupe', 'dedupe', '订单幂等去重', '按 order_id 去重', { keys: ['order_id'] }),
        step('quality', 'quality', '渠道质量门', '金额与订单号校验', { rules: [{ field: 'order_id', rule: 'unique' }, { field: 'amount', rule: 'min', value: 0 }] }),
        step('sink', 'sink', '写入湖仓', 'ads_douyin_orders', { target: 'ads_douyin_orders' }),
      ],
      quality_rules: [{ field: 'order_id', rule: 'unique', level: 'error' }, { field: 'amount', rule: 'min', value: 0, level: 'error' }],
    },
    {
      id: 3, name: '客户 360 标签融合', description: '融合客户主数据与企业微信标签，输出 CRM 可直接消费的客户 360 宽表。', folder: '客户域', owner_name: '兔南管理员', status: 'online', schedule: '0 3 * * *', schedule_enabled: true, mode: 'agent', tags: ['客户 360', 'Agent 编排'], source_connector_id: 4, connector_name: '企业微信客户', connector_type: 'WeCom', target_name: 'dws_customer_360', success_rate: 100, avg_duration_ms: 8920, last_run_at: iso(3, 4), last_run_status: 'success', updated_at: iso(3, 4), created_at: iso(192),
      steps: [
        step('source', 'source', '读取 · 企业微信客户', '抽取会员与标签', { object: 'customers' }),
        step('agent-map', 'agent_map', 'Agent 语义映射', '统一客户字段命名', { mapping: { level: '会员等级', total_spend: '累计消费' } }),
        step('dedupe', 'dedupe', '身份归一', '按 customer_id 去重', { keys: ['customer_id'] }),
        step('derive', 'derive', '客户价值分层', '按累计消费生成价值分桶', { operation: 'bucket', source: 'total_spend', cuts: [500, 2000, 8000], labels: ['潜力客', '成长客', '高价值', '黑金客'] }),
        step('quality', 'quality', '质量门', '主键唯一 · 金额非负', { rules: [{ field: 'customer_id', rule: 'unique' }] }),
        step('sink', 'sink', '写入客户 360', 'dws_customer_360', { target: 'dws_customer_360' }),
      ],
      quality_rules: [{ field: 'customer_id', rule: 'unique', level: 'error' }, { field: 'customer_name', rule: 'not_null', level: 'warn' }],
    },
    {
      id: 4, name: '每日经营日报', description: '每天 08:00 聚合渠道订单与 GMV，生成经营日报底表。', folder: '经营分析', owner_name: '兔南管理员', status: 'online', schedule: '0 8 * * *', schedule_enabled: true, mode: 'batch', tags: ['日报', '经营'], source_connector_id: 1, connector_name: 'MySQL · 订单主库', connector_type: 'MySQL', target_name: 'ads_daily_business', success_rate: 97.4, avg_duration_ms: 3150, last_run_at: iso(6, 0), last_run_status: 'success', updated_at: iso(6, 0), created_at: iso(168),
      steps: [
        step('source', 'source', '读取 · MySQL 订单主库', '抽取订单明细', { object: 'orders' }),
        step('agent-map', 'agent_map', 'Agent 口径对齐', '金额与渠道字段标准化', { mapping: { amount: '订单金额', channel: '渠道' } }),
        step('filter', 'filter', '过滤无效订单', '保留已支付 / 已发货 / 已完成', { field: 'status', op: 'in', value: ['已支付', '已发货', '已完成'] }),
        step('aggregate', 'aggregate', '聚合经营指标', '按渠道汇总 GMV', { group_by: ['channel'], metric: 'amount', op: 'sum', as: 'gmv' }),
        step('quality', 'quality', '质量门', '渠道非空 · GMV 非负', { rules: [{ field: 'channel', rule: 'not_null' }, { field: 'gmv', rule: 'min', value: 0 }] }),
        step('sink', 'sink', '写入经营日报表', 'ads_daily_business', { target: 'ads_daily_business' }),
      ],
      quality_rules: [{ field: 'channel', rule: 'not_null', level: 'error' }, { field: 'gmv', rule: 'min', value: 0, level: 'error' }],
    },
    {
      id: 5, name: '行为事件实时清洗', description: '消费 Kafka 埋点事件，完成幂等去重、类型修正与标准明细落湖。', folder: '行为域', owner_name: '值班工程师', status: 'online', schedule: '*/5 * * * *', schedule_enabled: true, mode: 'stream', tags: ['Kafka', '实时'], source_connector_id: 6, connector_name: 'Kafka 行为流', connector_type: 'Kafka', target_name: 'dwd_user_event_stream', success_rate: 99.1, avg_duration_ms: 1860, last_run_at: iso(5, 12), last_run_status: 'success', updated_at: iso(5, 12), created_at: iso(120),
      steps: [
        step('source', 'source', '读取 · Kafka 行为流', '消费 user_events', { topic: 'user_events' }),
        step('agent-map', 'agent_map', 'Agent 语义识别', '统一主键与时间字段', { mapping: { user_id: '用户编号', event_time: '事件时间' } }),
        step('dedupe', 'dedupe', '事件幂等去重', '按 event_id 精确去重', { keys: ['event_id'] }),
        step('cast', 'cast', '时长类型修正', 'duration_sec → integer', { field: 'duration_sec', to: 'integer' }),
        step('quality', 'quality', '质量门', '事件主键唯一 · 时长非负', { rules: [{ field: 'event_id', rule: 'unique' }] }),
        step('sink', 'sink', '写入行为明细层', 'dwd_user_event_stream', { target: 'dwd_user_event_stream' }),
      ],
      quality_rules: [{ field: 'event_id', rule: 'unique', level: 'error' }, { field: 'duration_sec', rule: 'min', value: 0, level: 'warn' }],
    },
    {
      id: 6, name: '财务退款台账清洗', description: '清洗支付账单与退款记录，脱敏后进入财务对账底表。', folder: '财务域', owner_name: '数据架构师', status: 'paused', schedule: '0 2 * * *', schedule_enabled: false, mode: 'batch', tags: ['财务', '草稿'], source_connector_id: 9, connector_name: '微信支付账单', connector_type: 'WeChat Pay', target_name: 'dwd_finance_refund', success_rate: 95.2, avg_duration_ms: 2340, last_run_at: iso(31, 30), last_run_status: 'failed', updated_at: iso(14), created_at: iso(96),
      steps: [
        step('source', 'source', '读取 · 微信支付账单', '抽取支付与退款流水', { object: 'payments' }),
        step('filter', 'filter', '筛选异常流水', '聚焦已退款与待确认', { field: 'status', op: 'in', value: ['已退款', '待确认'] }),
        step('cast', 'cast', '金额精度修正', '统一两位小数', { field: 'amount', to: 'decimal' }),
        step('dedupe', 'dedupe', '流水去重', '按 payment_id 去重', { keys: ['payment_id'] }),
        step('sink', 'sink', '写入财务底表', 'dwd_finance_refund', { target: 'dwd_finance_refund' }),
      ],
      quality_rules: [{ field: 'payment_id', rule: 'unique', level: 'error' }],
    },
  ]
}

function makeRun(id, pipelineId, pipelineName, trigger, status, hoursAgo, durationMs, rowsRead, rowsWritten, rowsRejected, quality, error = '') {
  const started = iso(hoursAgo)
  const finished = new Date(new Date(started).getTime() + durationMs).toISOString()
  const logs = status === 'failed'
    ? [
        { time: started, step: '读取数据源', level: 'success', message: `读取 ${rowsRead.toLocaleString()} 行`, duration_ms: Math.round(durationMs * 0.35) },
        { time: finished, step: '写入目标', level: 'error', message: error, duration_ms: Math.round(durationMs * 0.65) },
      ]
    : [
        { time: started, step: '读取数据源', level: 'success', message: `读取 ${rowsRead.toLocaleString()} 行`, duration_ms: Math.round(durationMs * 0.32) },
        { time: new Date(new Date(started).getTime() + durationMs * 0.32).toISOString(), step: 'Agent 语义映射', level: 'success', message: '字段映射完成，0 个冲突', duration_ms: Math.round(durationMs * 0.22) },
        { time: new Date(new Date(started).getTime() + durationMs * 0.54).toISOString(), step: '转换与质量门', level: 'success', message: `质量得分 ${quality}，拦截 ${rowsRejected.toLocaleString()} 行`, duration_ms: Math.round(durationMs * 0.3) },
        { time: finished, step: '写入目标', level: 'success', message: `写入 ${rowsWritten.toLocaleString()} 行`, duration_ms: Math.round(durationMs * 0.16) },
      ]
  return { id, pipeline_id: pipelineId, pipeline_name: pipelineName, pipeline_mode: pipelineId === 1 || pipelineId === 5 ? 'stream' : pipelineId === 3 ? 'agent' : 'batch', trigger, status, started_at: started, finished_at: finished, duration_ms: durationMs, rows_read: rowsRead, rows_written: rowsWritten, rows_rejected: rowsRejected, bytes_processed: rowsWritten * 128, quality_score: quality, logs, error_message: error }
}

function makeRuns() {
  const rows = [
    ['订单履约实时同步', 1, 'schedule', 'success', 0.8, 4280, 56000, 55364, 636, 98.2],
    ['订单履约实时同步', 1, 'schedule', 'success', 2, 3910, 49200, 48910, 290, 99.1],
    ['客户 360 标签融合', 3, 'schedule', 'success', 3.1, 8920, 12480, 12480, 0, 100],
    ['抖音订单入湖', 2, 'api', 'success', 4.3, 6710, 18340, 18106, 234, 97.6],
    ['行为事件实时清洗', 5, 'schedule', 'success', 5.2, 1870, 184200, 183920, 280, 99.4],
    ['每日经营日报', 4, 'schedule', 'success', 6, 3150, 56000, 56, 0, 100],
    ['抖音订单入湖', 2, 'schedule', 'failed', 7.8, 15000, 0, 0, 0, 0],
    ['客户 360 标签融合', 3, 'agent', 'success', 9.4, 8010, 11400, 11400, 0, 100],
    ['订单履约实时同步', 1, 'schedule', 'success', 11.6, 4120, 53800, 53110, 690, 97.8],
    ['行为事件实时清洗', 5, 'schedule', 'success', 13.2, 2040, 201300, 200870, 430, 98.6],
    ['每日经营日报', 4, 'schedule', 'success', 25.7, 3410, 55900, 56, 0, 100],
    ['抖音订单入湖', 2, 'api', 'success', 27.4, 7200, 19120, 18879, 241, 96.9],
    ['订单履约实时同步', 1, 'manual', 'success', 29, 3900, 45600, 45502, 98, 100],
    ['财务退款台账清洗', 6, 'manual', 'failed', 31.5, 2800, 0, 0, 0, 0],
  ]
  return rows.map((r, index) => makeRun(14 - index, r[1], r[0], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[3] === 'failed' ? '连接器超时：上游 API 在 10 秒内没有响应' : ''))
}

function makeDatasets() {
  const orderColumns = [
    { name: 'order_id', type: 'string', coverage: 100 }, { name: 'customer_name', type: 'string', coverage: 100 },
    { name: 'channel_name', type: 'string', coverage: 100 }, { name: 'order_amount', type: 'decimal', coverage: 100 },
    { name: 'order_tier', type: 'string', coverage: 100 }, { name: 'status', type: 'string', coverage: 100 },
    { name: 'paid_at', type: 'timestamp', coverage: 100 },
  ]
  const orderSample = [
    { order_id: 'TN202612180001', customer_name: '陈知夏', channel_name: '小程序', order_amount: 1288.0, order_tier: '超高客单', status: '已完成', paid_at: '2026-12-18 09:42' },
    { order_id: 'TN202612180002', customer_name: '林一诺', channel_name: '抖音', order_amount: 368.5, order_tier: '中客单', status: '已发货', paid_at: '2026-12-18 09:36' },
    { order_id: 'TN202612180003', customer_name: '周嘉禾', channel_name: '天猫', order_amount: 699.0, order_tier: '高客单', status: '已完成', paid_at: '2026-12-18 09:18' },
    { order_id: 'TN202612180004', customer_name: '许清和', channel_name: '企业微信', order_amount: 89.9, order_tier: '低客单', status: '已支付', paid_at: '2026-12-18 08:55' },
    { order_id: 'TN202612180005', customer_name: '沈星野', channel_name: '小程序', order_amount: 520.0, order_tier: '高客单', status: '已发货', paid_at: '2026-12-18 08:40' },
  ]
  return [
    { id: 1, name: '订单履约明细', table_name: 'dwd_order_fulfillment', description: '统一清洗后的订单明细，覆盖履约与金额字段。', domain: '交易域', owner_name: '兔南管理员', source_connector_id: 1, connector_name: 'MySQL · 订单主库', pipeline_id: 1, pipeline_name: '订单履约实时同步', rows_count: 584216, quality_score: 98.2, freshness_at: iso(0, 13), updated_at: iso(0, 13), columns: orderColumns, sample: orderSample, lineage: { sources: ['MySQL · 订单主库'], pipeline: '订单履约实时同步', target: 'dwd_order_fulfillment', steps: ['增量 CDC', 'Agent 语义映射', '过滤无效订单', '金额精度修正', '订单主键去重', '质量门', '写入明细层'] } },
    { id: 2, name: '抖音渠道订单', table_name: 'ads_douyin_orders', description: '抖音店铺标准订单，已过滤取消单并去重。', domain: '渠道域', owner_name: '数据架构师', source_connector_id: 2, connector_name: '抖音电商 API', pipeline_id: 2, pipeline_name: '抖音订单入湖', rows_count: 184320, quality_score: 97.6, freshness_at: iso(0, 38), updated_at: iso(0, 38), columns: orderColumns, sample: orderSample.map((row) => ({ ...row, channel_name: '抖音' })), lineage: { sources: ['抖音电商 API'], pipeline: '抖音订单入湖', target: 'ads_douyin_orders', steps: ['REST 拉取', '字段对齐', '过滤取消单', '订单去重', '渠道质量门', '写入湖仓'] } },
    { id: 3, name: '客户 360 宽表', table_name: 'dws_customer_360', description: '客户标签、价值分层与活跃信息的一站式视图。', domain: '客户域', owner_name: '兔南管理员', source_connector_id: 4, connector_name: '企业微信客户', pipeline_id: 3, pipeline_name: '客户 360 标签融合', rows_count: 128460, quality_score: 100, freshness_at: iso(3, 4), updated_at: iso(3, 4), columns: [
      { name: 'customer_id', type: 'string', coverage: 100 }, { name: 'customer_name', type: 'string', coverage: 100 }, { name: 'member_level', type: 'string', coverage: 100 }, { name: 'city', type: 'string', coverage: 98.4 }, { name: 'lifetime_value', type: 'decimal', coverage: 100 }, { name: 'value_tier', type: 'string', coverage: 100 }, { name: 'last_active', type: 'date', coverage: 96.8 },
    ], sample: [
      { customer_id: 'C10001', customer_name: '陈知夏', member_level: '金卡', city: '上海', lifetime_value: 12680, value_tier: '黑金客', last_active: '2026-12-18' },
      { customer_id: 'C10002', customer_name: '林一诺', member_level: '银卡', city: '杭州', lifetime_value: 3280.5, value_tier: '高价值', last_active: '2026-12-17' },
      { customer_id: 'C10003', customer_name: '周嘉禾', member_level: '普通', city: '成都', lifetime_value: 680, value_tier: '成长客', last_active: '2026-12-16' },
      { customer_id: 'C10004', customer_name: '许清和', member_level: '黑金', city: '深圳', lifetime_value: 15820, value_tier: '黑金客', last_active: '2026-12-18' },
    ], lineage: { sources: ['企业微信客户', 'MySQL · 订单主库'], pipeline: '客户 360 标签融合', target: 'dws_customer_360', steps: ['多源读取', '身份归一', '标签融合', '价值分层', '质量门', '写入宽表'] } },
    { id: 4, name: '每日经营指标', table_name: 'ads_daily_business', description: '按渠道聚合的订单数与 GMV，供经营日报使用。', domain: '经营分析', owner_name: '兔南管理员', source_connector_id: 1, connector_name: 'MySQL · 订单主库', pipeline_id: 4, pipeline_name: '每日经营日报', rows_count: 56, quality_score: 100, freshness_at: iso(6, 0), updated_at: iso(6, 0), columns: [
      { name: 'channel_name', type: 'string', coverage: 100 }, { name: 'gmv', type: 'decimal', coverage: 100 }, { name: 'order_count', type: 'integer', coverage: 100 },
    ], sample: [
      { channel_name: '小程序', gmv: 18420.5, order_count: 1284 }, { channel_name: '抖音', gmv: 15680, order_count: 962 }, { channel_name: '天猫', gmv: 12840.2, order_count: 735 }, { channel_name: '线下门店', gmv: 9610.8, order_count: 421 }, { channel_name: '企业微信', gmv: 7288.4, order_count: 386 },
    ], lineage: { sources: ['MySQL · 订单主库'], pipeline: '每日经营日报', target: 'ads_daily_business', steps: ['抽取订单', '口径对齐', '有效订单过滤', '渠道聚合', '质量门', '写入指标表'] } },
    { id: 5, name: '行为事件明细', table_name: 'dwd_user_event_stream', description: 'App / 小程序实时埋点事件标准明细。', domain: '行为域', owner_name: '值班工程师', source_connector_id: 6, connector_name: 'Kafka 行为流', pipeline_id: 5, pipeline_name: '行为事件实时清洗', rows_count: 4270000, quality_score: 99.4, freshness_at: iso(0, 1), updated_at: iso(0, 1), columns: [
      { name: 'event_id', type: 'string', coverage: 100 }, { name: 'member_id', type: 'string', coverage: 99.2 }, { name: 'event_type', type: 'string', coverage: 100 }, { name: 'page', type: 'string', coverage: 99.8 }, { name: 'device', type: 'string', coverage: 100 }, { name: 'duration_sec', type: 'integer', coverage: 100 }, { name: 'event_at', type: 'timestamp', coverage: 100 },
    ], sample: [
      { event_id: 'E900184', member_id: 'U4092', event_type: 'purchase', page: '/checkout', device: 'iOS', duration_sec: 184, event_at: '2026-12-18T09:48:02Z' },
      { event_id: 'E900183', member_id: 'U2188', event_type: 'add_cart', page: '/goods/1024', device: 'MiniProgram', duration_sec: 62, event_at: '2026-12-18T09:47:51Z' },
      { event_id: 'E900182', member_id: 'U7781', event_type: 'search', page: '/search', device: 'Android', duration_sec: 23, event_at: '2026-12-18T09:47:44Z' },
      { event_id: 'E900181', member_id: 'U3302', event_type: 'view_item', page: '/goods/2048', device: 'Web', duration_sec: 46, event_at: '2026-12-18T09:47:31Z' },
    ], lineage: { sources: ['Kafka 行为流'], pipeline: '行为事件实时清洗', target: 'dwd_user_event_stream', steps: ['消费事件流', '语义识别', '幂等去重', '类型修正', '质量门', '写入明细层'] } },
  ]
}

function makeThroughput() {
  const labels = ['22:00', '00:00', '02:00', '04:00', '06:00', '08:00', '10:00', '12:00', '14:00', '16:00', '18:00', '20:00']
  const rows = [28400, 35800, 31200, 26900, 42100, 56800, 73400, 68900, 84500, 79200, 62400, 48600]
  return labels.map((label, index) => ({ label, rows: rows[index], runs: Math.max(1, Math.round(rows[index] / 14000)) }))
}

function makeOverview(pipelines, runs, connectors, datasets) {
  const successful = runs.filter((run) => run.started_at >= iso(24) && run.status === 'success').length
  const total = runs.filter((run) => run.started_at >= iso(24)).length
  return {
    stats: {
      online_pipelines: pipelines.filter((p) => p.status === 'online').length,
      pipelines_total: pipelines.length,
      runs_24h: total,
      success_rate: total ? Number(((successful / total) * 100).toFixed(1)) : 100,
      rows_written_24h: 584216,
      avg_duration_ms: 4310,
      connectors_connected: connectors.filter((c) => c.status === 'connected').length,
      connectors_total: connectors.length,
      datasets_total: datasets.length,
      quality_avg: 98.8,
      latest_freshness: iso(0, 1),
    },
    throughput: makeThroughput(),
    recent_runs: runs.slice(0, 7),
    top_pipelines: pipelines.filter((p) => p.status === 'online').slice(0, 5),
    connector_health: [...connectors].sort((a, b) => b.health_score - a.health_score).slice(0, 6),
    datasets,
    insights: [
      { tone: 'warning', title: '一个渠道连接需要留意', body: '“抖音订单入湖”最近 24 小时出现 1 次失败，建议把超时重试从 2 次提升到 4 次。', action: '查看运行', target: '/app/runs' },
      { tone: 'success', title: 'Agent 发现 3 个可优化点', body: '订单同步链路可合并两个字段转换节点，预计减少 18% 的运行耗时。', action: '交给 Agent 优化', target: '/app/agent' },
      { tone: 'info', title: '核心数据新鲜度良好', body: '订单、客户与行为域均在最近 2 小时内更新，平均质量分保持 98.8。', action: '查看数据目录', target: '/app/catalog' },
    ],
    activity: [
      { id: 1, action: 'pipeline.run', detail: '订单履约实时同步运行成功，写入 55,364 行', user_name: '系统调度', created_at: iso(0, 13) },
      { id: 2, action: 'pipeline.update', detail: 'Agent 优化了金额精度转换节点', user_name: '兔南管理员', created_at: iso(0, 48) },
      { id: 3, action: 'agent.plan', detail: 'Agent 生成客户 360 流水线计划', user_name: '兔南管理员', created_at: iso(1, 26) },
      { id: 4, action: 'connector.test', detail: 'MySQL · 订单主库连接测试通过，延迟 32ms', user_name: '值班工程师', created_at: iso(2, 10) },
    ],
  }
}

export function createDemoState() {
  const connectors = makeConnectors()
  const pipelines = makePipelines()
  const runs = makeRuns()
  const datasets = makeDatasets()
  const overview = makeOverview(pipelines, runs, connectors, datasets)
  return {
    user: { id: 1, username: 'admin', nickname: '兔南管理员', role: 'ADMIN', avatar_color: '#2038F5' },
    connectors, pipelines, runs, datasets, overview,
    agent_history: [
      { id: 1, title: '客户 360 标签融合', updated_at: iso(5, 58), messages: [{ role: 'user', content: '把企业微信客户和订单数据合成一张客户 360 宽表，按消费金额分层。' }, { role: 'assistant', content: '已生成 6 个节点的客户 360 流水线，并加入主键唯一与金额范围检查。' }] },
    ],
  }
}

export function loadDemoWorkspace() {
  const fresh = createDemoState()
  try {
    const raw = localStorage.getItem(DEMO_KEY)
    if (!raw) return fresh
    const saved = JSON.parse(raw)
    if (saved.version !== DEMO_KEY || !saved.data) return fresh
    const data = saved.data
    const merged = {
      ...fresh,
      ...data,
      user: data.user || fresh.user,
      overview: data.overview || fresh.overview,
    }
    merged.overview.stats.pipelines_total = merged.pipelines.length
    merged.overview.stats.online_pipelines = merged.pipelines.filter((p) => p.status === 'online').length
    merged.overview.stats.datasets_total = merged.datasets.length
    merged.overview.stats.connectors_total = merged.connectors.length
    merged.overview.stats.connectors_connected = merged.connectors.filter((c) => c.status === 'connected').length
    merged.overview.top_pipelines = merged.pipelines.filter((p) => p.status === 'online').slice(0, 5)
    merged.overview.recent_runs = merged.runs.slice(0, 7)
    merged.overview.datasets = merged.datasets.slice(0, 5)
    return merged
  } catch (error) {
    return fresh
  }
}

export function persistDemoWorkspace(state) {
  try {
    const snapshot = {
      user: state.user,
      connectors: state.connectors,
      pipelines: state.pipelines,
      runs: state.runs.slice(0, 80),
      datasets: state.datasets,
      overview: state.overview,
      agent_history: state.agent_history,
    }
    localStorage.setItem(DEMO_KEY, JSON.stringify({ version: DEMO_KEY, saved_at: new Date().toISOString(), data: snapshot }))
  } catch (error) {
    // Storage can be unavailable in private browsing or embedded previews.
  }
}

export function resetDemoWorkspace() {
  try { localStorage.removeItem(DEMO_KEY) } catch (error) { /* noop */ }
  return createDemoState()
}

function planStep(id, type, name, subtitle, config = {}) {
  return { id, type, name, subtitle, config }
}

export function createDemoPlan(prompt) {
  const text = String(prompt || '').toLowerCase()
  if (text.includes('客户') || text.includes('会员') || text.includes('360') || text.includes('画像')) {
    return {
      name: '客户 360 标签融合', description: '融合企业微信客户与交易数据，生成客户价值分层宽表。', source_connector_id: 4, source_connector_name: '企业微信客户', target_name: 'dws_customer_360', schedule: '0 3 * * *', mode: 'agent', tags: ['Agent 生成', '客户 360'], confidence: 0.94, estimated_build_seconds: 26, generated_by: 'tunan-local-agent',
      steps: [
        planStep('source', 'source', '读取 · 企业微信客户', '增量抽取会员与标签', { object: 'customers' }),
        planStep('agent-map', 'agent_map', 'Agent 语义映射', '统一会员与消费字段命名', { mapping: { level: '会员等级', total_spend: '累计消费' } }),
        planStep('dedupe', 'dedupe', '身份归一', '按 customer_id 去重', { keys: ['customer_id'] }),
        planStep('derive', 'derive', '价值分层', '按累计消费分四层', { operation: 'bucket', source: 'total_spend', cuts: [500, 2000, 8000], labels: ['潜力客', '成长客', '高价值', '黑金客'] }),
        planStep('quality', 'quality', '质量门', '主键唯一 · 消费金额非负', { rules: [{ field: 'customer_id', rule: 'unique' }, { field: 'total_spend', rule: 'min', value: 0 }] }),
        planStep('sink', 'sink', '写入客户 360 宽表', 'dws_customer_360', { target: 'dws_customer_360' }),
      ],
      quality_rules: [{ field: 'customer_id', rule: 'unique', level: 'error' }, { field: 'customer_name', rule: 'not_null', level: 'warn' }, { field: 'total_spend', rule: 'min', value: 0, level: 'warn' }],
      explanation: ['识别到客户 360 分析意图，优先复用企业微信客户连接器。', '增加身份归一与价值分层，结果可直接进入 CRM 和经营分析。', '主键重复会被质量门硬拦截，空姓名和负消费只触发告警。'],
    }
  }
  if (text.includes('kafka') || text.includes('实时') || text.includes('行为') || text.includes('埋点')) {
    return {
      name: '行为事件实时清洗', description: '消费 Kafka 埋点事件，完成幂等去重、类型修正与标准明细落湖。', source_connector_id: 6, source_connector_name: 'Kafka 行为流', target_name: 'dwd_user_event_stream', schedule: '*/5 * * * *', mode: 'stream', tags: ['Agent 生成', '实时'], confidence: 0.96, estimated_build_seconds: 22, generated_by: 'tunan-local-agent',
      steps: [
        planStep('source', 'source', '读取 · Kafka 行为流', '消费 user_events 主题', { topic: 'user_events' }),
        planStep('agent-map', 'agent_map', 'Agent 语义识别', '识别事件主键与用户编号', { mapping: { user_id: '用户编号', event_time: '事件时间' } }),
        planStep('dedupe', 'dedupe', '事件幂等去重', '按 event_id 精确去重', { keys: ['event_id'] }),
        planStep('cast', 'cast', '时长类型修正', 'duration_sec → integer', { field: 'duration_sec', to: 'integer' }),
        planStep('quality', 'quality', '质量门', '主键唯一 · 时长非负', { rules: [{ field: 'event_id', rule: 'unique' }, { field: 'duration_sec', rule: 'min', value: 0 }] }),
        planStep('sink', 'sink', '写入行为明细层', 'dwd_user_event_stream', { target: 'dwd_user_event_stream' }),
      ],
      quality_rules: [{ field: 'event_id', rule: 'unique', level: 'error' }, { field: 'duration_sec', rule: 'min', value: 0, level: 'warn' }],
      explanation: ['识别到实时行为流场景，优先接入 Kafka 连接器。', '已加入事件去重，避免上游重放造成重复统计。', '微批调度设为每 5 分钟，兼顾时效与成本。'],
    }
  }
  if (text.includes('日报') || text.includes('报表') || text.includes('汇总') || text.includes('gmv') || text.includes('经营')) {
    return {
      name: '每日经营日报', description: '按渠道聚合有效订单的订单数与 GMV，产出经营分析底表。', source_connector_id: 1, source_connector_name: 'MySQL · 订单主库', target_name: 'ads_daily_business', schedule: '0 8 * * *', mode: 'agent', tags: ['Agent 生成', '经营日报'], confidence: 0.95, estimated_build_seconds: 24, generated_by: 'tunan-local-agent',
      steps: [
        planStep('source', 'source', '读取 · MySQL 订单主库', '增量抽取订单明细', { object: 'orders' }),
        planStep('filter', 'filter', '过滤无效订单', '保留已支付 / 已发货 / 已完成', { field: 'status', op: 'in', value: ['已支付', '已发货', '已完成'] }),
        planStep('agent-map', 'agent_map', 'Agent 口径对齐', '金额与渠道字段标准化', { mapping: { amount: '订单金额', channel: '渠道' } }),
        planStep('aggregate', 'aggregate', '聚合经营指标', '按渠道汇总 GMV 与订单数', { group_by: ['channel'], metric: 'amount', op: 'sum', as: 'gmv' }),
        planStep('quality', 'quality', '质量门', '渠道非空 · GMV 非负', { rules: [{ field: 'channel', rule: 'not_null' }, { field: 'gmv', rule: 'min', value: 0 }] }),
        planStep('sink', 'sink', '写入经营日报表', 'ads_daily_business', { target: 'ads_daily_business' }),
      ],
      quality_rules: [{ field: 'channel', rule: 'not_null', level: 'error' }, { field: 'gmv', rule: 'min', value: 0, level: 'error' }],
      explanation: ['识别到经营日报需求，自动选择订单主库作为数据源。', '内置无效订单过滤与渠道聚合，输出可直接用于 BI。', '渠道空值与负 GMV 会触发硬拦截。'],
    }
  }
  return {
    name: '订单履约标准同步', description: '从订单主库增量抽取订单，完成语义映射、金额修正、去重与质量校验后写入数仓。', source_connector_id: 1, source_connector_name: 'MySQL · 订单主库', target_name: 'dwd_order_fulfillment', schedule: '*/15 * * * *', mode: 'agent', tags: ['Agent 生成', '订单'], confidence: 0.93, estimated_build_seconds: 28, generated_by: 'tunan-local-agent',
    steps: [
      planStep('source', 'source', '读取 · MySQL 订单主库', '增量 CDC 抽取 orders', { object: 'orders' }),
      planStep('filter', 'filter', '过滤无效订单', '保留已支付 / 已发货 / 已完成', { field: 'status', op: 'in', value: ['已支付', '已发货', '已完成'] }),
      planStep('agent-map', 'agent_map', 'Agent 语义映射', '统一业务字段口径', { mapping: { amount: '订单金额', channel: '来源渠道' } }),
      planStep('cast', 'cast', '金额精度修正', '统一为两位小数', { field: 'amount', to: 'decimal' }),
      planStep('dedupe', 'dedupe', '订单主键去重', '按 order_id 保证幂等', { keys: ['order_id'] }),
      planStep('quality', 'quality', '质量门', '订单号唯一 · 金额非负', { rules: [{ field: 'order_id', rule: 'unique' }, { field: 'amount', rule: 'min', value: 0 }] }),
      planStep('sink', 'sink', '写入订单明细层', 'dwd_order_fulfillment', { target: 'dwd_order_fulfillment' }),
    ],
    quality_rules: [{ field: 'order_id', rule: 'unique', level: 'error' }, { field: 'amount', rule: 'min', value: 0, level: 'error' }, { field: 'channel', rule: 'not_null', level: 'warn' }],
    explanation: ['识别到订单同步意图，自动选择最匹配的业务库连接器。', '生成 7 个节点覆盖读取、过滤、语义映射、类型修正、去重、质量门和写入。', '主键与金额采用硬拦截，渠道空值采用告警。'],
  }
}

export function parseDelimited(text) {
  const rows = []
  let row = []
  let cell = ''
  let quoted = false
  for (let i = 0; i < text.length; i += 1) {
    const char = text[i]
    const next = text[i + 1]
    if (char === '"' && quoted && next === '"') { cell += '"'; i += 1 }
    else if (char === '"') quoted = !quoted
    else if (char === ',' && !quoted) { row.push(cell); cell = '' }
    else if ((char === '\n' || char === '\r') && !quoted) {
      if (char === '\r' && next === '\n') i += 1
      row.push(cell)
      if (row.some((value) => value.trim() !== '')) rows.push(row)
      row = []
      cell = ''
    } else cell += char
  }
  row.push(cell)
  if (row.some((value) => value.trim() !== '')) rows.push(row)
  if (rows.length < 2) return []
  const headers = rows[0].map((item) => item.trim())
  return rows.slice(1).map((values) => Object.fromEntries(headers.map((header, index) => [header, (values[index] ?? '').trim()])))
}

export async function parseUploadFile(file) {
  const text = await file.text()
  const lower = file.name.toLowerCase()
  if (lower.endsWith('.json') || lower.endsWith('.ndjson')) {
    let parsed
    if (lower.endsWith('.ndjson')) parsed = text.split(/\r?\n/).filter(Boolean).map((line) => JSON.parse(line))
    else parsed = JSON.parse(text)
    if (parsed && !Array.isArray(parsed) && Array.isArray(parsed.rows)) parsed = parsed.rows
    if (parsed && !Array.isArray(parsed) && typeof parsed === 'object') parsed = [parsed]
    if (!Array.isArray(parsed)) throw new Error('JSON 必须是对象数组，或包含 rows 数组')
    return parsed.filter((item) => item && typeof item === 'object').slice(0, 500)
  }
  return parseDelimited(text).slice(0, 500)
}

export function inferDemoColumns(rows) {
  if (!rows?.length) return []
  const keys = []
  rows.slice(0, 30).forEach((row) => Object.keys(row).forEach((key) => { if (!keys.includes(key)) keys.push(key) }))
  return keys.map((name) => {
    const raw = rows.find((row) => row[name] !== null && row[name] !== undefined && row[name] !== '')?.[name]
    const numeric = typeof raw === 'string' && raw.trim() !== '' && Number.isFinite(Number(raw))
    const value = numeric ? Number(raw) : raw
    let type = 'string'
    if (typeof value === 'number') type = Number.isInteger(value) ? 'integer' : 'decimal'
    if (typeof value === 'boolean') type = 'boolean'
    const filled = rows.filter((row) => row[name] !== null && row[name] !== undefined && row[name] !== '').length
    return { name, type, coverage: Number(((filled / rows.length) * 100).toFixed(1)), nullable: filled < rows.length }
  })
}

export function buildPreviewRows(pipeline) {
  const connectorId = pipeline?.source_connector_id
  const date = new Date()
  if (connectorId === 4 || pipeline?.target_name?.includes('customer')) {
    return [
      { customer_id: 'C10001', customer_name: '陈知夏', member_level: '金卡', city: '上海', lifetime_value: 12680.0, value_tier: '黑金客', last_active: date.toISOString().slice(0, 10) },
      { customer_id: 'C10002', customer_name: '林一诺', member_level: '银卡', city: '杭州', lifetime_value: 3280.5, value_tier: '高价值', last_active: date.toISOString().slice(0, 10) },
      { customer_id: 'C10003', customer_name: '周嘉禾', member_level: '普通', city: '成都', lifetime_value: 680.0, value_tier: '成长客', last_active: date.toISOString().slice(0, 10) },
      { customer_id: 'C10004', customer_name: '许清和', member_level: '黑金', city: '深圳', lifetime_value: 15820.0, value_tier: '黑金客', last_active: date.toISOString().slice(0, 10) },
    ]
  }
  if (pipeline?.target_name?.includes('daily') || pipeline?.steps?.some((item) => item.type === 'aggregate')) {
    return [
      { channel: '小程序', gmv: 18420.5, order_count: 1284 },
      { channel: '抖音', gmv: 15680.0, order_count: 962 },
      { channel: '天猫', gmv: 12840.2, order_count: 735 },
      { channel: '线下门店', gmv: 9610.8, order_count: 421 },
      { channel: '企业微信', gmv: 7288.4, order_count: 386 },
    ]
  }
  if (connectorId === 6 || pipeline?.target_name?.includes('event')) {
    return [
      { event_id: 'E900184', member_id: 'U4092', event_type: 'purchase', page: '/checkout', device: 'iOS', duration_sec: 184, event_at: date.toISOString() },
      { event_id: 'E900183', member_id: 'U2188', event_type: 'add_cart', page: '/goods/1024', device: 'MiniProgram', duration_sec: 62, event_at: date.toISOString() },
      { event_id: 'E900182', member_id: 'U7781', event_type: 'search', page: '/search', device: 'Android', duration_sec: 23, event_at: date.toISOString() },
    ]
  }
  return [
    { order_id: 'TN202612180001', customer_name: '陈知夏', channel: '小程序', amount: 1288.0, status: '已完成', city: '上海', order_tier: '超高客单' },
    { order_id: 'TN202612180002', customer_name: '林一诺', channel: '抖音', amount: 368.5, status: '已发货', city: '杭州', order_tier: '中客单' },
    { order_id: 'TN202612180003', customer_name: '周嘉禾', channel: '天猫', amount: 699.0, status: '已完成', city: '成都', order_tier: '高客单' },
    { order_id: 'TN202612180004', customer_name: '许清和', channel: '企业微信', amount: 89.9, status: '已支付', city: '深圳', order_tier: '低客单' },
  ]
}

export { sleep, iso }
