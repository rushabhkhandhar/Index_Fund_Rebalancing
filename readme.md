
## Project Overview & Objectives

**Title:** Nifty 50 Index Fund Rebalancing Simulation (2020-2024)
**Subtitle:** A High-Fidelity Passive Investment Engine

**The Challenge: Precision in Passive Investing**
*   **Tracking Error:** Replicating a benchmark index requires handling complex daily changes, not just buying stocks.
*   **Operational Complexity:** Indices frequently change constituents (Additions/Deletions) and undergo corporate actions (Splits, Bonuses).
*   **Cash Drag:** Uninvested dividends can significantly lower long-term returns.

**Project Objective**
*   **Build:** A robust, event-driven simulation engine to replicate Nifty 50 performance.
*   **Automate:** The complex logic of corporate actions and rebalancing events.
*   **Optimize:** Minimize tracking error and transaction costs through "Smart Rebalancing" (Individual Stock Swaps).

---

 System Architecture & Methodology

**Four-Phase Modular Design**
1.  **Data Ingestion:** Validates OHLCV, constituents, and corporate action data.
2.  **Simulation Engine:** "Time-Travel" loop iterating day-by-day (No look-ahead bias).
3.  **Event Handlers:** Executes trades and processes corporate actions.
4.  **Analytics:** Calculates performance metrics and generates visualizations.

**Core Mechanics**
*   **Market-Cap Weighting:** Capital allocation mirrors official Nifty 50 methodology.
*   **Point-in-Time Accuracy:** Portfolio updates use only data available on the specific simulation date.
*   **Fail-Fast Validation:** Ensures data integrity before simulation start.

---

 Advanced Event Handling

**1. Corporate Actions: Preserving Shareholder Value**
*   **Dividends:** Automatically credited to cash on Ex-Date; reinvested to minimize cash drag.
*   **Stock Splits & Bonuses:** Share counts and prices adjusted inversely to maintain total portfolio value (e.g., 1:10 split = 10x shares, 0.1x price).

**2. Smart Rebalancing: Individual Stock Swaps**
*   **Strategy:** Instead of selling the entire portfolio during index changes, the engine performs surgical swaps.
    *   *Action:* **Sell** only the excluded stock (e.g., Vedanta) -> **Buy** only the included stock (e.g., Apollo Hospitals).
*   **Benefit:** Drastically reduces transaction costs and tax implications compared to full portfolio churn.
*   **Efficiency:** Maintains index alignment with minimal turnover (Total Transactions: 328 over 4 years).

---

 Performance Results & Conclusion

**Simulation Results (Oct 2020 – Dec 2024)**

| Metric | Performance |
| :--- | :--- |
| **Initial Investment** | ₹10,000,000 (₹1 Crore) |
| **Final Portfolio Value** | **₹26,174,242** (₹2.61 Crores) |
| **Total Return** | **+161.74%** |
| **Annualized Return (CAGR)** | **+37.29%** |
| **Cash Management** | Avg. Cash: 12.56% (Efficiently Reinvested) |

**Key Insights**
*   **High Fidelity:** The simulation successfully tracked the post-2020 market rally with precision.
*   **Strategic Efficiency:** The "Individual Stock Swap" method proved superior for cost efficiency.
*   **Conclusion:** A passive market-cap weighted strategy, when automated with correct event handling, delivers robust index-tracking returns.

---
