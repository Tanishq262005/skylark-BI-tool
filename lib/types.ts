export interface DealRecord {
  id: string;
  dealName: string;
  ownerCode: string;
  clientCode: string;
  dealStatus: 'Won' | 'Dead' | 'Open' | 'On Hold' | string;
  closeDateActual: string | null;
  closureProbability: 'High' | 'Medium' | 'Low' | null;
  probabilityWeight: number;
  maskedDealValue: number;
  tentativeCloseDate: string | null;
  tentativeQuarter: string | null;
  dealStage: string;
  productDeal: string | null;
  sector: string;
  normalizedSector: string;
  createdDate: string | null;
  isSpuriousHeader?: boolean;
}

export interface WorkOrderRecord {
  id: string;
  dealName: string;
  customerCode: string;
  serialNumber: string;
  natureOfWork: string;
  lastExecutedMonth: string | null;
  executionStatus: 'Completed' | 'Ongoing' | 'Executed until current month' | 'Not Started' | 'Pause / struck' | 'Partial Completed' | 'Details pending from Client' | string;
  dataDeliveryDate: string | null;
  dateOfPoLoi: string | null;
  documentType: string;
  probableStartDate: string | null;
  probableEndDate: string | null;
  bdKamPersonnelCode: string;
  sector: string;
  normalizedSector: string;
  typeOfWork: string;
  softwarePlatform: string;
  lastInvoiceDate: string | null;
  latestInvoiceNo: string | null;
  amountExclGst: number;
  amountInclGst: number;
  billedValueExclGst: number;
  billedValueInclGst: number;
  collectedAmountInclGst: number;
  amountToBeBilledExclGst: number;
  amountToBeBilledInclGst: number;
  amountReceivable: number;
  arPriorityAccount: string | null;
  quantityByOps: string | null;
  quantitiesAsPerPo: string | null;
  quantityBilledTillDate: string | null;
  balanceInQuantity: string | null;
  invoiceStatus: string | null;
  actualBillingMonth: string | null;
  woStatusBilled: string | null;
  billingStatus: string | null;
}

export interface CrossBoardReconciliation {
  dealName: string;
  clientCode: string;
  ownerCode: string;
  sector: string;
  dealStatus: string;
  dealStage: string;
  salesDealValue: number;
  workOrderCount: number;
  poValueExclGst: number;
  poValueInclGst: number;
  billedValueExclGst: number;
  collectedValueInclGst: number;
  unbilledBacklogExclGst: number;
  outstandingAr: number;
  executionStatus: string;
  deliveryDate: string | null;
  hasExecutionDiscrepancy: boolean;
  discrepancyNotes: string[];
}

export interface DataHealthReport {
  dealsTotalRaw: number;
  dealsValid: number;
  dealsSpuriousHeadersRemoved: number;
  dealsMissingValueCount: number;
  dealsMissingValuePercentage: number;
  dealsMissingProbCount: number;
  dealsMissingCloseDateCount: number;
  woTotalRaw: number;
  woValid: number;
  woMissingDeliveryDateCount: number;
  woMissingInvoiceCount: number;
  woTotalPoValueExcl: number;
  woTotalPoValueIncl: number;
  woTotalBilledExcl: number;
  woTotalCollectedIncl: number;
  woTotalUnbilledExcl: number;
  woTotalAr: number;
  crossBoardMatchCount: number;
  crossBoardOrphanWonDealsCount: number;
  crossBoardOrphanWorkOrdersCount: number;
  confidenceScore: number;
  caveats: string[];
}

export interface ChartSeries {
  key: string;
  label: string;
  color: string;
}

export interface ChartConfig {
  type: 'bar' | 'pie' | 'funnel' | 'line' | 'waterfall' | 'radar';
  title: string;
  subtitle?: string;
  data: any[];
  xKey?: string;
  yKeys?: ChartSeries[];
}

export interface TableConfig {
  headers: string[];
  rows: (string | number)[][];
  highlightFirstColumn?: boolean;
}

export interface AgentMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  confidence?: number;
  reasoningSteps?: string[];
  caveats?: string[];
  clarifyingQuestion?: string;
  suggestedFollowUps?: string[];
  chartConfig?: ChartConfig;
  tableConfig?: TableConfig;
  dataSummary?: Record<string, any>;
  sources?: string[];
  executionTimeMs?: number;
}

export interface ExecutiveBrief {
  period: string;
  generatedAt: string;
  keyMetrics: {
    label: string;
    value: string;
    numericVal?: number;
    change?: string;
    status: 'good' | 'warning' | 'critical' | 'neutral';
    subtext?: string;
  }[];
  executiveSummary: string;
  pipelineAnalysis: {
    totalDeals: number;
    totalPipelineValue: number;
    weightedPipelineValue: number;
    wonDealsValue: number;
    openDealsValue: number;
    deadDealsValue: number;
    winRateByValue: number;
    winRateByCount: number;
    topSectors: { sector: string; value: number; count: number; wonValue: number; winRate: number }[];
    topOwners: { owner: string; value: number; count: number; wonValue: number }[];
  };
  operationsAnalysis: {
    totalWorkOrders: number;
    completedCount: number;
    ongoingCount: number;
    delayedOrPausedCount: number;
    notStartedCount: number;
    deliveryHealthRate: number;
    softwarePlatformBreakdown: { platform: string; count: number }[];
  };
  financialAnalysis: {
    totalPoBookedExcl: number;
    totalPoBookedIncl: number;
    totalBilledExcl: number;
    unbilledBacklogExcl: number;
    cashCollectedIncl: number;
    outstandingAr: number;
    collectionEfficiency: number;
    billingEfficiency: number;
  };
  criticalRisks: {
    category: 'Revenue Gap' | 'Unbilled Backlog' | 'AR Risk' | 'Execution Stagnation' | 'Data Quality';
    severity: 'High' | 'Medium' | 'Low';
    title: string;
    description: string;
    impact: string;
    actionItem: string;
  }[];
  founderRecommendations: string[];
}

export interface MondayCredentials {
  apiToken: string;
  dealsBoardId?: string;
  workOrdersBoardId?: string;
  useLiveApi: boolean;
  isConnected: boolean;
  lastSyncedAt?: string;
  connectionError?: string;
}
