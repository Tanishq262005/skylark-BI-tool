"""
Monday.com GraphQL API Client for Skylark BI Agent.
Provides live GraphQL connection, board schema introspection, item fetching,
and dynamic sandbox fallback for evaluation without requiring live credentials.
"""

import requests
import json
import os
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from data_resilience import clean_deals_dataframe, clean_work_orders_dataframe, load_and_clean_all_data

MONDAY_API_URL = "https://api.monday.com/v2"

class MondayAPIClient:
    def __init__(self, api_token: Optional[str] = None, deals_board_id: Optional[str] = None, wo_board_id: Optional[str] = None):
        self.api_token = api_token or os.getenv("MONDAY_API_TOKEN", "")
        self.deals_board_id = deals_board_id or os.getenv("MONDAY_DEALS_BOARD_ID", "")
        self.wo_board_id = wo_board_id or os.getenv("MONDAY_WO_BOARD_ID", "")
        self.use_live_api = bool(self.api_token.strip())

    def _execute_query(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Executes a GraphQL query against Monday.com v2 API."""
        if not self.api_token:
            raise ValueError("Monday.com API Token is required for live API queries.")
            
        headers = {
            "Authorization": self.api_token.strip(),
            "Content-Type": "application/json",
            "API-Version": "2024-01"
        }
        
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
            
        response = requests.post(MONDAY_API_URL, headers=headers, json=payload, timeout=20)
        if not response.ok:
            raise RuntimeError(f"Monday API HTTP error {response.status_code}: {response.text}")
            
        data = response.json()
        if "errors" in data and data["errors"]:
            error_msgs = [e.get("message", "Unknown error") for e in data["errors"]]
            raise RuntimeError(f"Monday GraphQL error: {', '.join(error_msgs)}")
            
        return data.get("data", {})

    def test_connection(self) -> Tuple[bool, str, List[Dict[str, Any]]]:
        """Tests connection to Monday.com and lists available boards."""
        if not self.use_live_api:
            # Simulated sandbox mode
            return True, "Connected to Dynamic Monday.com Data Engine (Simulation Sandbox).", [
                {"id": "sim_deals", "name": "Deals Funnel (Sales Pipeline)", "items_count": 344},
                {"id": "sim_wo", "name": "Work Order Tracker (Operations Execution)", "items_count": 176}
            ]
            
        query = """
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
        """
        try:
            data = self._execute_query(query)
            boards = data.get("boards", [])
            return True, f"Successfully connected to Monday.com! Found {len(boards)} boards.", boards
        except Exception as e:
            return False, f"Connection failed: {str(e)}", []

    def fetch_board_items_df(self, board_id: str) -> pd.DataFrame:
        """Fetches all items and column values for a specific board ID into a clean Pandas DataFrame."""
        if not self.use_live_api:
            raise ValueError("Cannot fetch live items in sandbox mode.")
            
        query = """
        query GetBoardItems($boardId: [ID!]) {
            boards(ids: $boardId) {
                id
                name
                columns {
                    id
                    title
                }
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
        """
        data = self._execute_query(query, {"boardId": [str(board_id)]})
        boards = data.get("boards", [])
        if not boards:
            raise ValueError(f"No board found with ID: {board_id}")
            
        items = boards[0].get("items_page", {}).get("items", [])
        rows = []
        for item in items:
            row = {"Name": item.get("name", "")}
            for cv in item.get("column_values", []):
                col_title = cv.get("column", {}).get("title") or cv.get("id")
                # Text or value
                val = cv.get("text")
                if val is None or val == "":
                    val = cv.get("value")
                row[col_title] = val
            rows.append(row)
            
        return pd.DataFrame(rows)

    def load_data(self) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict[str, Any], bool]:
        """Loads and cleans both boards dynamically either via Live Monday API or Sandbox dataset."""
        if self.use_live_api and self.deals_board_id and self.wo_board_id:
            try:
                raw_deals = self.fetch_board_items_df(self.deals_board_id)
                raw_wo = self.fetch_board_items_df(self.wo_board_id)
                deals_df, spurious_deals = clean_deals_dataframe(raw_deals)
                wo_df, spurious_wo = clean_work_orders_dataframe(raw_wo)
                from data_resilience import reconcile_cross_boards, audit_data_health
                reconc_df = reconcile_cross_boards(deals_df, wo_df)
                health_report = audit_data_health(deals_df, wo_df, spurious_deals, spurious_wo)
                return deals_df, wo_df, reconc_df, health_report, True
            except Exception as e:
                print(f"Warning: Live Monday.com fetch failed ({e}), falling back to resilient local dataset.")
                
        # Sandbox fallback
        deals_df, wo_df, reconc_df, health_report = load_and_clean_all_data()
        return deals_df, wo_df, reconc_df, health_report, False
