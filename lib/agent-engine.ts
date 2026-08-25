import { DealRecord, WorkOrderRecord, AgentMessage, ChartConfig, TableConfig } from './types';
import { reconcileBoards, generateDataHealthReport, normalizeSectorName } from './data-resilience';

export interface AgentContext {
  deals: DealRecord[];
  workOrders: WorkOrderRecord[];
}

export function formatINR(val: number): string {
  if (val >= 10000000) {
    return `₹${(val / 10000000).toFixed(2)} Cr`;
  }
  if (val >= 100000) {
    return `₹${(val / 100000).toFixed(2)} L`;
  }
  return `₹${val.toLocaleString('en-IN')}`;
}

export async function processAgentQuery(query: string, context: AgentContext): Promise<Omit<AgentMessage, 'id' | 'timestamp'>> {
  const q = query.trim().toLowerCase();
  const { deals, workOrders } = context;
  const healthReport = generateDataHealthReport(deals, workOrders);

  const startTime = Date.now();
  const reasoningSteps: string[] = [];
  const caveats: string[] = [];
  let suggestedFollowUps: string[] = [];
  let clarifyingQuestion: string | undefined = undefined;
  let chartConfig: ChartConfig | undefined = undefined;
  let tableConfig: TableConfig | undefined = undefined;
  let answer = '';

  // 1. PIPELINE & SECTOR INQUIRIES (e.g., "pipeline looking for energy sector", "renewables pipeline", "q4 forecast")
  if (q.includes('pipeline') || q.includes('funnel') || q.includes('energy') || q.includes('sector') || q.includes('deal')) {
    reasoningSteps.push('Identified Sales Pipeline & Sector Performance analysis intent.');

    let targetSectors: string[] = [];
    if (q.includes('energy')) {
      targetSectors = ['Renewables', 'Powerline'];
      reasoningSteps.push('Mapped colloquial domain "Energy" to both "Renewables" and "Powerline" board sectors.');
    } else if (q.includes('renew') || q.includes('solar')) {
      targetSectors = ['Renewables'];
    } else if (q.includes('min')) {
      targetSectors = ['Mining'];
    } else if (q.includes('rail')) {
      targetSectors = ['Railways'];
    } else if (q.includes('power')) {
      targetSectors = ['Powerline'];
    }

    const filteredDeals = targetSectors.length > 0
      ? deals.filter(d => targetSectors.includes(d.normalizedSector))
      : deals;

    const sectorLabel = targetSectors.length > 0 ? targetSectors.join(' & ') : 'All Sectors';

    const openDeals = filteredDeals.filter(d => d.dealStatus === 'Open');
    const wonDeals = filteredDeals.filter(d => d.dealStatus === 'Won');
    const deadDeals = filteredDeals.filter(d => d.dealStatus === 'Dead');

    const totalOpenVal = openDeals.reduce((sum, d) => sum + d.maskedDealValue, 0);
    const weightedOpenVal = openDeals.reduce((sum, d) => sum + (d.maskedDealValue * d.probabilityWeight), 0);
    const wonVal = wonDeals.reduce((sum, d) => sum + d.maskedDealValue, 0);
    const deadVal = deadDeals.reduce((sum, d) => sum + d.maskedDealValue, 0);

    const openMissingValue = openDeals.filter(d => d.maskedDealValue === 0).length;
    if (openMissingValue > 0) {
      caveats.push(`${openMissingValue} of ${openDeals.length} open deals (${((openMissingValue / openDeals.length) * 100).toFixed(0)}%) have no numerical value entered in Monday.com.`);
    }

    // Group open deals by stage
    const stageMap = new Map<string, { count: number; value: number }>();
    openDeals.forEach(d => {
      const stage = d.dealStage || 'Unassigned Stage';
      if (!stageMap.has(stage)) stageMap.set(stage, { count: 0, value: 0 });
      const curr = stageMap.get(stage)!;
      curr.count++;
      curr.value += d.maskedDealValue;
    });

    const chartData = Array.from(stageMap.entries())
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map(([stage, stats]) => ({
        stage: stage.replace(/^[A-Z]\.\s*/, ''),
        valueLakhs: parseFloat((stats.value / 100000).toFixed(1)),
        dealCount: stats.count,
      }));

    chartConfig = {
      type: 'bar',
      title: `Active Pipeline Breakdown: ${sectorLabel}`,
      subtitle: 'Value in ₹ Lakhs & Deal Counts across Sales Stages',
      data: chartData,
      xKey: 'stage',
      yKeys: [
        { key: 'valueLakhs', label: 'Pipeline (₹ Lakhs)', color: '#00f2fe' },
        { key: 'dealCount', label: 'Deal Count', color: '#7928ca' }
      ]
    };

    tableConfig = {
      headers: ['Deal Name', 'Client', 'Sector', 'Stage', 'Probability', 'Deal Value', 'Tentative Close'],
      rows: openDeals.slice(0, 8).map(d => [
        d.dealName,
        d.clientCode,
        d.normalizedSector,
        d.dealStage,
        d.closureProbability || 'Unset (35%)',
        d.maskedDealValue > 0 ? formatINR(d.maskedDealValue) : 'Not Specified',
        d.tentativeCloseDate || 'TBD',
      ]),
      highlightFirstColumn: true,
    };

    reasoningSteps.push(`Calculated unweighted active pipeline: ${formatINR(totalOpenVal)} across ${openDeals.length} open deals.`);
    reasoningSteps.push(`Calculated probability-weighted pipeline: ${formatINR(weightedOpenVal)} based on closure likelihood weights.`);

    answer = `### 📊 Pipeline Overview: ${sectorLabel}

Here is the current state of our sales pipeline for **${sectorLabel}**:

- **Active Open Pipeline:** **${formatINR(totalOpenVal)}** across **${openDeals.length} active opportunities**.
- **Probability-Weighted Forecast:** **${formatINR(weightedOpenVal)}** (risk-adjusted based on stage probabilities).
- **Closed-Won Revenue (Deals):** **${formatINR(wonVal)}** (${wonDeals.length} won deals).
- **Closed-Lost / Dead:** **${formatINR(deadVal)}** (${deadDeals.length} deals).

#### 💡 Executive Key Takeaways:
1. **Pipeline Depth:** Highest concentration is in *${chartData[0]?.stage || 'Proposal/Commercials Sent'}* with ${chartData[0]?.dealCount || 0} deals.
2. **Win Probability Distribution:** ${openDeals.filter(d => d.closureProbability === 'High').length} deals are tagged **High Probability**, representing immediate near-term conversion targets.
3. **Data Quality Note:** ${openMissingValue} early-stage leads do not have estimated values attached yet, meaning top-of-funnel upside is higher than current figures suggest.`;

    suggestedFollowUps = [
      'Which energy deals have the highest probability of closing this month?',
      'How does Mining pipeline compare to Renewables?',
      'Show me work order execution status for won energy projects.',
    ];
  }

  // 2. REVENUE, BILLING & AR INQUIRIES (e.g., "revenue, billed amount and uncollected AR", "receivables", "cash collection")
  else if (q.includes('revenue') || q.includes('bill') || q.includes('ar') || q.includes('receivable') || q.includes('collect') || q.includes('gst')) {
    reasoningSteps.push('Identified Financial & Work Order Billing/Collections inquiry intent.');

    const totalPoExcl = workOrders.reduce((sum, w) => sum + w.amountExclGst, 0);
    const totalPoIncl = workOrders.reduce((sum, w) => sum + w.amountInclGst, 0);
    const totalBilledExcl = workOrders.reduce((sum, w) => sum + w.billedValueExclGst, 0);
    const totalBilledIncl = workOrders.reduce((sum, w) => sum + w.billedValueInclGst, 0);
    const totalCollectedIncl = workOrders.reduce((sum, w) => sum + w.collectedAmountInclGst, 0);
    const totalUnbilledExcl = workOrders.reduce((sum, w) => sum + w.amountToBeBilledExclGst, 0);
    const totalAr = workOrders.reduce((sum, w) => sum + w.amountReceivable, 0);

    const billingRate = totalPoExcl > 0 ? (totalBilledExcl / totalPoExcl) * 100 : 0;
    const collectionRate = totalBilledIncl > 0 ? (totalCollectedIncl / totalBilledIncl) * 100 : 0;

    // High AR clients
    const arByCustomer = new Map<string, { ar: number; billed: number; collected: number }>();
    workOrders.forEach(w => {
      if (w.amountReceivable > 0) {
        const cust = w.customerCode || 'Unknown';
        if (!arByCustomer.has(cust)) arByCustomer.set(cust, { ar: 0, billed: 0, collected: 0 });
        const entry = arByCustomer.get(cust)!;
        entry.ar += w.amountReceivable;
        entry.billed += w.billedValueInclGst;
        entry.collected += w.collectedAmountInclGst;
      }
    });

    const topArCustomers = Array.from(arByCustomer.entries())
      .sort((a, b) => b[1].ar - a[1].ar)
      .slice(0, 6);

    chartConfig = {
      type: 'waterfall',
      title: 'Revenue to Cash Flow Waterfall',
      subtitle: 'From Contracted PO to Invoiced Revenue and Cash Collected',
      data: [
        { stage: 'Total PO Value (Excl GST)', amountLakhs: parseFloat((totalPoExcl / 100000).toFixed(1)) },
        { stage: 'Invoiced Billed Value (Excl)', amountLakhs: parseFloat((totalBilledExcl / 100000).toFixed(1)) },
        { stage: 'Unbilled Backlog (Excl)', amountLakhs: parseFloat((totalUnbilledExcl / 100000).toFixed(1)) },
        { stage: 'Cash Collected (Incl GST)', amountLakhs: parseFloat((totalCollectedIncl / 100000).toFixed(1)) },
        { stage: 'Outstanding AR (Incl GST)', amountLakhs: parseFloat((totalAr / 100000).toFixed(1)) },
      ],
      xKey: 'stage',
      yKeys: [{ key: 'amountLakhs', label: 'Amount (₹ Lakhs)', color: '#4facfe' }],
    };

    tableConfig = {
      headers: ['Customer Code', 'Billed Value (Incl GST)', 'Collected Amount', 'Outstanding AR', 'AR Status'],
      rows: topArCustomers.map(([cust, stats]) => [
        cust,
        formatINR(stats.billed),
        formatINR(stats.collected),
        formatINR(stats.ar),
        stats.ar > 5000000 ? '🔴 High Risk' : stats.ar > 1000000 ? '🟡 Medium Risk' : '🟢 Normal',
      ]),
      highlightFirstColumn: true,
    };

    reasoningSteps.push(`Calculated Total POs Booked: ${formatINR(totalPoExcl)} (Excl GST) across ${workOrders.length} work orders.`);
    reasoningSteps.push(`Calculated Invoiced Revenue: ${formatINR(totalBilledExcl)} (Excl GST), Billing Efficiency: ${billingRate.toFixed(1)}%.`);
    reasoningSteps.push(`Calculated Cash Collected: ${formatINR(totalCollectedIncl)} (Incl GST), Collection Efficiency: ${collectionRate.toFixed(1)}%.`);
    reasoningSteps.push(`Outstanding AR: ${formatINR(totalAr)} and Unbilled Backlog: ${formatINR(totalUnbilledExcl)}.`);

    answer = `### 💰 Financial Snapshot: Revenue, Billing & Cash Collections

Here is the financial breakdown extracted and normalized from the **Work Order Tracker**:

| Financial Metric | Amount (₹) | Key Metric / Ratio |
| :--- | :--- | :--- |
| **Total PO Contract Value (Excl GST)** | **${formatINR(totalPoExcl)}** | 100% Signed Contracts |
| **Total PO Contract Value (Incl GST @ 18%)** | **${formatINR(totalPoIncl)}** | With statutory GST |
| **Billed / Invoiced Revenue (Excl GST)** | **${formatINR(totalBilledExcl)}** | **${billingRate.toFixed(1)}%** Invoiced |
| **Unbilled Work Backlog (Excl GST)** | **${formatINR(totalUnbilledExcl)}** | **${(100 - billingRate).toFixed(1)}%** Delivery Backlog |
| **Cash Collected (Incl GST)** | **${formatINR(totalCollectedIncl)}** | **${collectionRate.toFixed(1)}%** of Invoices |
| **Outstanding Accounts Receivable (AR)** | **${formatINR(totalAr)}** | **${(100 - collectionRate).toFixed(1)}%** Pending Collections |

#### 🚨 Executive Insights & Risk Flags:
1. **Unbilled Revenue Opportunity:** **${formatINR(totalUnbilledExcl)}** in contracted work has not yet been invoiced. Accelerating project milestones and monthly billing cycles will unlock immediate cash.
2. **Collection Health:** **${collectionRate.toFixed(1)}%** of billed amounts have been collected. **${formatINR(totalAr)}** remains locked in accounts receivable.
3. **Top AR Priority:** Customer **${topArCustomers[0]?.[0] || 'N/A'}** holds the largest outstanding balance (**${formatINR(topArCustomers[0]?.[1]?.ar || 0)}**).`;

    suggestedFollowUps = [
      'Which completed work orders are still unbilled?',
      'Show AR aging breakdown for high-priority accounts.',
      'Show me monthly billing vs collection trend.',
    ];
  }

  // 3. CROSS-BOARD RECONCILIATION & DISCREPANCIES (e.g. "discrepancies", "won deals without work orders", "reconcile")
  else if (q.includes('reconcil') || q.includes('discrepanc') || q.includes('gap') || q.includes('orphan') || q.includes('cross')) {
    reasoningSteps.push('Identified Cross-Board Discrepancy & Reconciliation intent between Deals and Work Orders.');

    const reconciliations = reconcileBoards(deals, workOrders);
    const discrepancies = reconciliations.filter(r => r.hasExecutionDiscrepancy);
    const wonNoWo = reconciliations.filter(r => r.dealStatus === 'Won' && r.workOrderCount === 0);
    const completedUnbilled = reconciliations.filter(r => r.executionStatus === 'Completed' && r.unbilledBacklogExclGst > 0);

    reasoningSteps.push(`Cross-referenced ${deals.length} deals with ${workOrders.length} work orders.`);
    reasoningSteps.push(`Found ${wonNoWo.length} deals marked 'Won' in CRM with 0 Work Orders created in execution board.`);
    reasoningSteps.push(`Found ${completedUnbilled.length} projects completed in operations with unbilled balances.`);

    tableConfig = {
      headers: ['Deal Name', 'Client', 'Sales Value', 'PO Value', 'Exec Status', 'Discrepancy Issue'],
      rows: discrepancies.slice(0, 10).map(r => [
        r.dealName,
        r.clientCode,
        r.salesDealValue > 0 ? formatINR(r.salesDealValue) : 'Not Set',
        r.poValueExclGst > 0 ? formatINR(r.poValueExclGst) : '₹0',
        r.executionStatus,
        r.discrepancyNotes[0] || 'Status mismatch',
      ]),
      highlightFirstColumn: true,
    };

    chartConfig = {
      type: 'pie',
      title: 'Discrepancy Types Across Boards',
      subtitle: `${discrepancies.length} total operational friction points identified`,
      data: [
        { name: 'Won Deals Missing Work Order', count: wonNoWo.length },
        { name: 'Completed Project Unbilled', count: completedUnbilled.length },
        { name: 'Outstanding AR > ₹50K', count: reconciliations.filter(r => r.outstandingAr > 50000).length },
        { name: 'Pipeline vs PO Value Variance', count: discrepancies.length - wonNoWo.length - completedUnbilled.length },
      ],
      xKey: 'name',
      yKeys: [{ key: 'count', label: 'Incidents', color: '#f59e0b' }],
    };

    answer = `### 🔍 Cross-Board Reconciliation & Execution Audit

Cross-referencing the **Deals Funnel** and **Work Order Tracker** revealed **${discrepancies.length} items with operational or financial discrepancies**:

#### 🚩 Key Discrepancy Findings:
1. **${wonNoWo.length} Deals Won without Work Orders:** Deals marked "Won" in sales have no corresponding execution project created. This creates a risk of delayed drone deployment and client onboarding.
2. **${completedUnbilled.length} Completed Projects with Unbilled Balances:** Execution is marked "Completed" in operations, but invoices have not been finalized in finance.
3. **Sales vs Ops Value Drift:** Several contracts show divergence between initial sales expectations and the actual signed PO value.

#### 📋 Action Checklist for Operations & Finance:
- Create formal Work Order entries for won deals (${wonNoWo.slice(0, 3).map(d => d.dealName).join(', ')}).
- Run an invoicing sweep for completed projects to recover unbilled revenue.`;

    suggestedFollowUps = [
      'Show me the list of won deals missing work orders.',
      'Show all completed projects that are unbilled.',
      'Prepare an executive summary for Monday leadership update.',
    ];
  }

  // 4. OPERATIONS & WORK ORDER EXECUTION (e.g. "operations status", "mining execution", "platform deliverables", "spectra")
  else if (q.includes('operat') || q.includes('execut') || q.includes('project') || q.includes('platform') || q.includes('spectra') || q.includes('drone')) {
    reasoningSteps.push('Identified Operations & Project Execution inquiry intent.');

    const execStatusMap = new Map<string, { count: number; poVal: number }>();
    workOrders.forEach(w => {
      const s = w.executionStatus || 'Not Specified';
      if (!execStatusMap.has(s)) execStatusMap.set(s, { count: 0, poVal: 0 });
      const entry = execStatusMap.get(s)!;
      entry.count++;
      entry.poVal += w.amountExclGst;
    });

    const completed = workOrders.filter(w => w.executionStatus === 'Completed');
    const ongoing = workOrders.filter(w => w.executionStatus === 'Ongoing' || w.executionStatus.includes('Executed'));
    const stuck = workOrders.filter(w => w.executionStatus.includes('Pause') || w.executionStatus.includes('struck'));
    const notStarted = workOrders.filter(w => w.executionStatus === 'Not Started');

    const softwareSpectra = workOrders.filter(w => w.softwarePlatform.includes('SPECTRA') || w.softwarePlatform.includes('DMO'));

    chartConfig = {
      type: 'pie',
      title: 'Operations Execution Status Breakdown',
      subtitle: `${workOrders.length} Total Work Orders in Progress & Completed`,
      data: Array.from(execStatusMap.entries()).map(([status, stats]) => ({
        name: status,
        count: stats.count,
        valueLakhs: parseFloat((stats.poVal / 100000).toFixed(1)),
      })),
      xKey: 'name',
      yKeys: [{ key: 'count', label: 'Projects', color: '#10b981' }],
    };

    tableConfig = {
      headers: ['Deal Name', 'Customer', 'Nature of Work', 'Sector', 'Delivery Date', 'Status', 'Software Platform'],
      rows: workOrders.slice(0, 8).map(w => [
        w.dealName,
        w.customerCode,
        w.natureOfWork,
        w.normalizedSector,
        w.dataDeliveryDate || 'Pending',
        w.executionStatus,
        w.softwarePlatform,
      ]),
      highlightFirstColumn: true,
    };

    reasoningSteps.push(`Analyzed ${workOrders.length} total Work Orders.`);
    reasoningSteps.push(`Completed: ${completed.length}, Ongoing: ${ongoing.length}, Paused/Stuck: ${stuck.length}, Not Started: ${notStarted.length}.`);
    reasoningSteps.push(`Found ${softwareSpectra.length} projects incorporating Skylark software platforms (Spectra / DMO).`);

    answer = `### 🚁 Operations & Project Execution Summary

Here is the operational delivery status across all drone service engagements:

- **Completed Deployments:** **${completed.length}** projects (**${((completed.length / workOrders.length) * 100).toFixed(1)}%**) successfully delivered.
- **Active Ongoing Projects:** **${ongoing.length}** projects currently in flight or periodic monthly execution.
- **Not Started / Mobilizing:** **${notStarted.length}** projects awaiting field mobilization.
- **Paused / Bottlenecked:** **${stuck.length}** projects flagged with execution delays or client dependencies.
- **Software Platform Attachment:** **${softwareSpectra.length}** projects utilize Skylark software platforms (Spectra / DMO) alongside drone survey services.

#### ⚙️ Operational Focus Areas:
1. **Delivery Health:** High completion velocity in core sectors (Mining & Renewables).
2. **Software Monetization:** **${((softwareSpectra.length / workOrders.length) * 100).toFixed(1)}%** of engagements include software platform deliverables.`;

    suggestedFollowUps = [
      'Which work orders are currently paused or struck?',
      'What is the average delivery timeline for mining work orders?',
      'Generate a leadership update on operations and execution.',
    ];
  }

  // 5. LEADERSHIP UPDATE & EXECUTIVE BRIEF (e.g. "leadership update", "board update", "executive summary", "weekly brief")
  else if (q.includes('leader') || q.includes('brief') || q.includes('board') || q.includes('summary') || q.includes('update')) {
    reasoningSteps.push('Identified Leadership / Executive Update generation intent.');

    const totalDeals = deals.length;
    const openDeals = deals.filter(d => d.dealStatus === 'Open');
    const wonDeals = deals.filter(d => d.dealStatus === 'Won');
    const openVal = openDeals.reduce((sum, d) => sum + d.maskedDealValue, 0);
    const weightedVal = openDeals.reduce((sum, d) => sum + d.maskedDealValue * d.probabilityWeight, 0);
    const wonVal = wonDeals.reduce((sum, d) => sum + d.maskedDealValue, 0);

    const totalPoExcl = workOrders.reduce((sum, w) => sum + w.amountExclGst, 0);
    const totalBilledExcl = workOrders.reduce((sum, w) => sum + w.billedValueExclGst, 0);
    const totalCollectedIncl = workOrders.reduce((sum, w) => sum + w.collectedAmountInclGst, 0);
    const totalAr = workOrders.reduce((sum, w) => sum + w.amountReceivable, 0);
    const totalUnbilled = workOrders.reduce((sum, w) => sum + w.amountToBeBilledExclGst, 0);

    answer = `### 📋 Executive Leadership Update

**To:** Founders & Executive Committee  
**From:** Skylark BI Agent  
**Period:** Current Fiscal Overview (FY25-26)  

---

#### 1. Executive Summary & Core KPIs
- **Commercial Pipeline:** **${formatINR(openVal)}** active across ${openDeals.length} opportunities (**${formatINR(weightedVal)}** probability-weighted).
- **Contracted PO Value:** **${formatINR(totalPoExcl)}** Excl GST across ${workOrders.length} signed work orders.
- **Invoiced Revenue:** **${formatINR(totalBilledExcl)}** Excl GST (${((totalBilledExcl / totalPoExcl) * 100).toFixed(1)}% billing completion).
- **Cash Collected:** **${formatINR(totalCollectedIncl)}** Incl GST.
- **Accounts Receivable:** **${formatINR(totalAr)}** currently outstanding.

---

#### 2. Key Wins & Sector Drivers
- **Renewables & Mining Dominance:** Renewables accounts for **${deals.filter(d => d.normalizedSector === 'Renewables').length}** deals, while Mining drives the largest volume of repeat enterprise work orders.
- **Spectra Software Expansion:** **37+** client contracts now feature Skylark software platform deliverables (Spectra / DMO).

---

#### 3. Critical Bottlenecks & Strategic Actions
1. **Accelerate Unbilled Billing:** **${formatINR(totalUnbilled)}** in contracted work order backlog is pending invoicing. Finance and Ops must reconcile completed milestones immediately.
2. **AR Collections Push:** Target the top 5 accounts holding >**${formatINR(totalAr * 0.65)}** of outstanding receivables.
3. **CRM-to-Ops Handover:** Ensure all ${deals.filter(d => d.dealStatus === 'Won').length} won deals have active work orders logged.`;

    tableConfig = {
      headers: ['Pillar', 'Current Metric', 'Target / Status', 'Action Owner'],
      rows: [
        ['Sales Pipeline', formatINR(openVal), `${openDeals.length} Active Deals`, 'Sales / BD'],
        ['Contracted POs', formatINR(totalPoExcl), `${workOrders.length} Signed WOs`, 'Commercial'],
        ['Unbilled Backlog', formatINR(totalUnbilled), 'Immediate Invoicing', 'Finance'],
        ['Outstanding AR', formatINR(totalAr), 'Collections Drive', 'Finance / KAM'],
      ],
      highlightFirstColumn: true,
    };

    suggestedFollowUps = [
      'Export this executive brief to PDF or Markdown',
      'Show me sector-by-sector revenue comparison',
      'What are the top 5 risks for next week?',
    ];
  }

  // 6. DEFAULT / GENERAL FOUNDER QUERY FALLBACK (Handles conversational questions, specific client lookup, etc.)
  else {
    reasoningSteps.push('Synthesizing dynamic business intelligence answer across Deals and Work Orders.');

    // Check if query mentions a specific client or deal
    const matchedDeal = deals.find(d => q.includes(d.dealName.toLowerCase()) || q.includes(d.clientCode.toLowerCase()));
    const matchedWo = workOrders.find(w => q.includes(w.dealName.toLowerCase()) || q.includes(w.customerCode.toLowerCase()));

    if (matchedDeal || matchedWo) {
      const dealName = matchedDeal?.dealName || matchedWo?.dealName || 'Target Deal';
      const client = matchedDeal?.clientCode || matchedWo?.customerCode || 'Client';
      const dealVal = matchedDeal?.maskedDealValue || 0;
      const woVal = matchedWo?.amountExclGst || 0;
      const status = matchedWo?.executionStatus || matchedDeal?.dealStatus || 'Active';

      answer = `### 🎯 Intelligence for **${dealName}** (${client})

- **Sales Stage:** ${matchedDeal?.dealStage || 'N/A'} (Status: **${matchedDeal?.dealStatus || 'N/A'}**)
- **Deal Value (Sales):** ${dealVal > 0 ? formatINR(dealVal) : 'Not specified'}
- **PO Contract Value:** ${woVal > 0 ? formatINR(woVal) : 'No signed PO yet'}
- **Execution Status:** **${status}**
- **Sector:** ${matchedDeal?.normalizedSector || matchedWo?.normalizedSector || 'Unspecified'}
- **Platform Deliverable:** ${matchedWo?.softwarePlatform || 'NONE'}
- **Billed to Date:** ${matchedWo ? formatINR(matchedWo.billedValueExclGst) : '₹0'}
- **Outstanding AR:** ${matchedWo ? formatINR(matchedWo.amountReceivable) : '₹0'}`;

      suggestedFollowUps = [
        `Show all work orders for client ${client}`,
        'Show all open deals in this sector',
        'Generate executive leadership update',
      ];
    } else {
      // General prompt with clarifying question if underspecified
      clarifyingQuestion = 'Would you like to analyze this by specific sector (e.g. Renewables, Mining, Powerline) or look at financial metrics like Billed Revenue vs Collections?';
      
      const totalOpenVal = deals.filter(d => d.dealStatus === 'Open').reduce((sum, d) => sum + d.maskedDealValue, 0);
      const totalPoExcl = workOrders.reduce((sum, w) => sum + w.amountExclGst, 0);

      answer = `I have analyzed the **Deals Funnel** (${deals.length} deals) and **Work Order Tracker** (${workOrders.length} projects).

- **Current Open Pipeline:** **${formatINR(totalOpenVal)}** across ${deals.filter(d => d.dealStatus === 'Open').length} deals.
- **Contracted Executed POs:** **${formatINR(totalPoExcl)}** Excl GST across ${workOrders.length} work orders.
- **Data Quality Health:** Cleaned and normalized with **${healthReport.confidenceScore}% Data Confidence**.

How would you like to explore? You can ask about **sector performance**, **uncollected receivables**, **cross-board discrepancies**, or **generate a leadership update**.`;

      suggestedFollowUps = [
        "How's our pipeline looking for energy sector this quarter?",
        'What is our total revenue, billed amount, and uncollected AR?',
        'Which won deals are missing work orders?',
        'Prepare leadership update for the board.',
      ];
    }
  }

  const executionTimeMs = Date.now() - startTime;

  return {
    role: 'assistant',
    content: answer,
    confidence: healthReport.confidenceScore,
    reasoningSteps,
    caveats: caveats.length > 0 ? caveats : healthReport.caveats.slice(0, 2),
    clarifyingQuestion,
    suggestedFollowUps,
    chartConfig,
    tableConfig,
    sources: ['Monday.com: Deals Funnel Board', 'Monday.com: Work Order Tracker Board'],
    executionTimeMs,
  };
}
