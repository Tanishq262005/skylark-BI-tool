import { DealRecord, WorkOrderRecord, MondayCredentials } from './types';
import { cleanDealsData, cleanWorkOrdersData } from './data-resilience';
import { RAW_DEALS_DATA, RAW_WORK_ORDERS_DATA } from './raw-dataset';

export interface MondayBoardSummary {
  id: string;
  name: string;
  itemCount: number;
  columns: { id: string; title: string; type: string }[];
}

export class MondayClient {
  private apiToken: string;
  private dealsBoardId?: string;
  private workOrdersBoardId?: string;
  private useLiveApi: boolean;

  constructor(credentials: Partial<MondayCredentials> = {}) {
    this.apiToken = credentials.apiToken || process.env.MONDAY_API_TOKEN || '';
    this.dealsBoardId = credentials.dealsBoardId || process.env.MONDAY_DEALS_BOARD_ID;
    this.workOrdersBoardId = credentials.workOrdersBoardId || process.env.MONDAY_WO_BOARD_ID;
    this.useLiveApi = Boolean(credentials.useLiveApi && this.apiToken);
  }

  // GraphQL query executor
  private async executeGraphQL(query: string, variables: Record<string, any> = {}): Promise<any> {
    if (!this.apiToken) {
      throw new Error('Monday.com API Token is not configured.');
    }

    const response = await fetch('https://api.monday.com/v2', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': this.apiToken,
        'API-Version': '2024-01',
      },
      body: JSON.stringify({ query, variables }),
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Monday.com API error (${response.status}): ${errorText}`);
    }

    const result = await response.json();
    if (result.errors && result.errors.length > 0) {
      throw new Error(`Monday GraphQL error: ${result.errors.map((e: any) => e.message).join(', ')}`);
    }

    return result.data;
  }

  // Test connection & fetch available boards
  async testConnection(): Promise<{ success: boolean; boards: MondayBoardSummary[]; message: string }> {
    if (!this.useLiveApi || !this.apiToken) {
      // In sandbox/embedded mode, return simulated board introspection
      const { deals } = cleanDealsData(RAW_DEALS_DATA);
      const { workOrders } = cleanWorkOrdersData(RAW_WORK_ORDERS_DATA);
      return {
        success: true,
        boards: [
          {
            id: 'board_deals_simulated',
            name: 'Deals Funnel (Sales Pipeline)',
            itemCount: deals.length,
            columns: [
              { id: 'name', title: 'Deal Name', type: 'name' },
              { id: 'owner', title: 'Owner code', type: 'text' },
              { id: 'client', title: 'Client Code', type: 'text' },
              { id: 'status', title: 'Deal Status', type: 'status' },
              { id: 'stage', title: 'Deal Stage', type: 'status' },
              { id: 'value', title: 'Masked Deal value', type: 'numeric' },
              { id: 'sector', title: 'Sector/service', type: 'dropdown' },
              { id: 'prob', title: 'Closure Probability', type: 'status' },
              { id: 'close_date', title: 'Tentative Close Date', type: 'date' },
            ],
          },
          {
            id: 'board_wo_simulated',
            name: 'Work Order Tracker (Operations Execution)',
            itemCount: workOrders.length,
            columns: [
              { id: 'name', title: 'Deal name masked', type: 'name' },
              { id: 'customer', title: 'Customer Name Code', type: 'text' },
              { id: 'serial', title: 'Serial #', type: 'text' },
              { id: 'exec_status', title: 'Execution Status', type: 'status' },
              { id: 'sector', title: 'Sector', type: 'dropdown' },
              { id: 'po_excl', title: 'Amount in Rupees (Excl of GST)', type: 'numeric' },
              { id: 'billed_excl', title: 'Billed Value in Rupees (Excl of GST.)', type: 'numeric' },
              { id: 'collected_incl', title: 'Collected Amount in Rupees (Incl of GST.)', type: 'numeric' },
              { id: 'ar', title: 'Amount Receivable (Masked)', type: 'numeric' },
            ],
          },
        ],
        message: 'Connected to Dynamic Monday.com Data Engine (Simulation Sandbox).',
      };
    }

    try {
      const query = `
        query {
          boards(limit: 50) {
            id
            name
            items_count
            columns {
              id
              title
              type
            }
          }
        }
      `;
      const data = await this.executeGraphQL(query);
      const boards: MondayBoardSummary[] = (data?.boards || []).map((b: any) => ({
        id: b.id,
        name: b.name,
        itemCount: b.items_count || 0,
        columns: b.columns || [],
      }));

      return {
        success: true,
        boards,
        message: `Successfully connected to Monday.com! Found ${boards.length} boards.`,
      };
    } catch (err: any) {
      return {
        success: false,
        boards: [],
        message: `Connection failed: ${err.message}`,
      };
    }
  }

  // Fetch Deals from live Monday API or fallback dataset
  async fetchDeals(): Promise<{ deals: DealRecord[]; spuriousHeadersRemoved: number; isLive: boolean }> {
    if (!this.useLiveApi || !this.dealsBoardId) {
      const result = cleanDealsData(RAW_DEALS_DATA);
      return { ...result, isLive: false };
    }

    try {
      const query = `
        query GetDealsBoard($boardId: [ID!]) {
          boards(ids: $boardId) {
            id
            name
            items_page(limit: 500) {
              items {
                id
                name
                column_values {
                  id
                  text
                  value
                  column {
                    title
                  }
                }
              }
            }
          }
        }
      `;
      const data = await this.executeGraphQL(query, { boardId: [this.dealsBoardId] });
      const rawItems = data?.boards?.[0]?.items_page?.items || [];

      // Transform Monday column values into standard object map
      const mappedRows = rawItems.map((item: any) => {
        const row: Record<string, any> = { 'Deal Name': item.name };
        item.column_values?.forEach((cv: any) => {
          const colTitle = cv.column?.title || cv.id;
          row[colTitle] = cv.text || cv.value;
        });
        return row;
      });

      const result = cleanDealsData(mappedRows);
      return { ...result, isLive: true };
    } catch (err) {
      console.warn('Failed fetching live Monday deals, falling back to cached dataset:', err);
      const result = cleanDealsData(RAW_DEALS_DATA);
      return { ...result, isLive: false };
    }
  }

  // Fetch Work Orders from live Monday API or fallback dataset
  async fetchWorkOrders(): Promise<{ workOrders: WorkOrderRecord[]; spuriousHeadersRemoved: number; isLive: boolean }> {
    if (!this.useLiveApi || !this.workOrdersBoardId) {
      const result = cleanWorkOrdersData(RAW_WORK_ORDERS_DATA);
      return { ...result, isLive: false };
    }

    try {
      const query = `
        query GetWorkOrdersBoard($boardId: [ID!]) {
          boards(ids: $boardId) {
            id
            name
            items_page(limit: 500) {
              items {
                id
                name
                column_values {
                  id
                  text
                  value
                  column {
                    title
                  }
                }
              }
            }
          }
        }
      `;
      const data = await this.executeGraphQL(query, { boardId: [this.workOrdersBoardId] });
      const rawItems = data?.boards?.[0]?.items_page?.items || [];

      const mappedRows = rawItems.map((item: any) => {
        const row: Record<string, any> = { 'Deal name masked': item.name };
        item.column_values?.forEach((cv: any) => {
          const colTitle = cv.column?.title || cv.id;
          row[colTitle] = cv.text || cv.value;
        });
        return row;
      });

      const result = cleanWorkOrdersData(mappedRows);
      return { ...result, isLive: true };
    } catch (err) {
      console.warn('Failed fetching live Monday work orders, falling back to cached dataset:', err);
      const result = cleanWorkOrdersData(RAW_WORK_ORDERS_DATA);
      return { ...result, isLive: false };
    }
  }
}
