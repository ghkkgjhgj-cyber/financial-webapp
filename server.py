#!/usr/bin/env python3
"""
Simple HTTP server for a financial calculator web application.

This server uses only Python's standard library and serves two purposes:
  • It serves static files (HTML, CSS, JavaScript) that make up the front‑end of the
    financial calculator web app.
  • It exposes JSON endpoints that perform financial calculations on the server
    side. Each endpoint accepts a JSON body containing the inputs for a particular
    calculator and returns a JSON response with the computed results.

The calculators implemented include:
  – Simple interest (principal × rate × time)
  – Compound interest (future value with periodic compounding)
  – Equated monthly instalment (EMI) for loan repayment using the reducing–balance
    method
  – Systematic investment plan (SIP) future value
  – Return on investment (ROI)
  – Net present value (NPV) of a series of cash flows
  – Price‑to‑earnings (P/E) ratio

Run this script from the root of the project directory (where this file lives)
and the server will serve files relative to that directory. The server listens on
port 8000 by default. You can change the port by passing a `PORT` environment
variable or modifying the `PORT` constant below.

Example usage:
    python3 server.py

Then open your browser at http://localhost:8000/ to access the web app.
"""

import json
import os
from http.server import SimpleHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse


PORT = int(os.environ.get("PORT", 8000))


class FinancialCalculatorHandler(SimpleHTTPRequestHandler):
    """HTTP handler that serves static files and JSON calculator endpoints."""

    # Serve files from the directory where this script resides
    def __init__(self, *args, **kwargs):
        # Set the directory to the current working directory so that static files
        # (index.html, etc.) are served correctly regardless of where the
        # script is executed from.
        super().__init__(*args, directory=os.getcwd(), **kwargs)

    def do_POST(self):
        """Handle POST requests for JSON calculator endpoints."""
        parsed_path = urlparse(self.path)
        # Read and parse JSON body
        content_length = int(self.headers.get('Content-Length', 0))
        raw_body = self.rfile.read(content_length)
        try:
            data = json.loads(raw_body.decode('utf-8')) if raw_body else {}
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
            return

        # Dispatch based on path
        if parsed_path.path == '/calculate_simple_interest':
            result = self.calculate_simple_interest(data)
        elif parsed_path.path == '/calculate_compound_interest':
            result = self.calculate_compound_interest(data)
        elif parsed_path.path == '/calculate_emi':
            result = self.calculate_emi(data)
        elif parsed_path.path == '/calculate_sip':
            result = self.calculate_sip(data)
        elif parsed_path.path == '/calculate_roi':
            result = self.calculate_roi(data)
        elif parsed_path.path == '/calculate_npv':
            result = self.calculate_npv(data)
        elif parsed_path.path == '/calculate_pe_ratio':
            result = self.calculate_pe_ratio(data)
        else:
            self.send_error(404, "Endpoint not found")
            return

        # Send JSON response
        response_body = json.dumps(result).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(response_body)))
        self.end_headers()
        self.wfile.write(response_body)

    # Calculator implementations
    def calculate_simple_interest(self, data):
        """Calculate simple interest and total amount.

        Expects JSON with keys:
          principal (float), rate (percentage as float), time (years as float)
        Returns a dict with 'interest' and 'total'.
        """
        try:
            principal = float(data.get('principal', 0))
            rate = float(data.get('rate', 0)) / 100.0
            time = float(data.get('time', 0))
        except (TypeError, ValueError):
            return {'error': 'Invalid numeric values'}
        interest = principal * rate * time
        total = principal + interest
        return {'interest': interest, 'total': total}

    def calculate_compound_interest(self, data):
        """Calculate compound interest and future value.

        Expects JSON with keys:
          principal (float), rate (percentage as float), times_compounded (int),
          time (years as float)
        Returns a dict with 'future_value' and 'interest'.
        """
        try:
            principal = float(data.get('principal', 0))
            rate = float(data.get('rate', 0)) / 100.0
            n = int(data.get('times_compounded', 1))
            t = float(data.get('time', 0))
        except (TypeError, ValueError):
            return {'error': 'Invalid numeric values'}
        future_value = principal * (1 + rate / n) ** (n * t)
        interest = future_value - principal
        return {'future_value': future_value, 'interest': interest}

    def calculate_emi(self, data):
        """Calculate Equated Monthly Instalment (EMI) using the reducing‑balance method.

        Expects JSON with keys:
          principal (float): loan amount
          annual_rate (float): annual interest rate (percentage)
          tenure_years (float or int): loan tenure in years
        Returns a dict with 'emi', 'total_payment' and 'total_interest'.

        The formula used is:
          EMI = P * [ r * (1 + r)^n ] / [ (1 + r)^n – 1 ]
        where P is the principal, r is the monthly interest rate, and n is the
        total number of monthly payments.
        """
        try:
            principal = float(data.get('principal', 0))
            annual_rate = float(data.get('annual_rate', 0)) / 100.0
            tenure_years = float(data.get('tenure_years', 0))
        except (TypeError, ValueError):
            return {'error': 'Invalid numeric values'}
        # Convert annual rate to monthly and number of payments
        r = annual_rate / 12.0
        n = int(tenure_years * 12)
        if n <= 0 or principal <= 0:
            return {'error': 'Principal and tenure must be positive'}
        if r == 0:
            emi = principal / n
        else:
            emi = principal * (r * (1 + r) ** n) / ((1 + r) ** n - 1)
        total_payment = emi * n
        total_interest = total_payment - principal
        return {'emi': emi, 'total_payment': total_payment, 'total_interest': total_interest}

    def calculate_sip(self, data):
        """Calculate future value of a Systematic Investment Plan (SIP).

        Expects JSON with keys:
          monthly_investment (float): amount invested each period
          annual_rate (float): expected annual rate of return (percentage)
          years (float or int): number of years
          compounding_frequency (int, optional): number of compounding periods per year
            (defaults to 12 for monthly compounding)
        Returns a dict with 'future_value'.

        The formula used is:
            FV = P * [ ((1 + r/n)^(n*t) - 1) / (r/n) ]
        where P is the periodic investment, r is the annual rate (decimal), n is
        the compounding frequency, and t is the number of years.
        """
        try:
            monthly_investment = float(data.get('monthly_investment', 0))
            annual_rate = float(data.get('annual_rate', 0)) / 100.0
            years = float(data.get('years', 0))
            n = int(data.get('compounding_frequency', 12))
        except (TypeError, ValueError):
            return {'error': 'Invalid numeric values'}
        if monthly_investment <= 0 or years <= 0 or n <= 0:
            return {'error': 'Investment, years and frequency must be positive'}
        # Rate per period
        r_over_n = annual_rate / n
        periods = n * years
        if r_over_n == 0:
            # If rate is zero, future value is just principal times number of periods
            future_value = monthly_investment * periods
        else:
            future_value = monthly_investment * ((1 + r_over_n) ** periods - 1) / r_over_n
        return {'future_value': future_value}

    def calculate_roi(self, data):
        """Calculate return on investment (ROI).

        Expects JSON with keys:
          cost (float): cost of the investment
          current_value (float): current or final value of the investment
        Returns a dict with 'roi' (decimal) and 'roi_percentage'.

        ROI is computed as (current_value - cost) / cost.
        """
        try:
            cost = float(data.get('cost', 0))
            current_value = float(data.get('current_value', 0))
        except (TypeError, ValueError):
            return {'error': 'Invalid numeric values'}
        if cost == 0:
            return {'error': 'Cost must be non‑zero'}
        roi = (current_value - cost) / cost
        return {'roi': roi, 'roi_percentage': roi * 100.0}

    def calculate_npv(self, data):
        """Calculate net present value (NPV) of a series of cash flows.

        Expects JSON with keys:
          discount_rate (float): required return or discount rate (percentage)
          initial_investment (float): initial cash outflow (should be positive)
          cash_flows (list of numbers): list of cash flow amounts for periods 1..n
        Returns a dict with 'npv'.

        NPV = sum_{t=1 to n} (cash_flow[t] / (1 + i)^t) - initial_investment
        """
        try:
            discount_rate = float(data.get('discount_rate', 0)) / 100.0
            initial_investment = float(data.get('initial_investment', 0))
            cash_flows = data.get('cash_flows', [])
            cash_flows = [float(cf) for cf in cash_flows]
        except (TypeError, ValueError):
            return {'error': 'Invalid numeric values'}
        npv = -initial_investment
        for t, cf in enumerate(cash_flows, start=1):
            npv += cf / ((1 + discount_rate) ** t)
        return {'npv': npv}

    def calculate_pe_ratio(self, data):
        """Calculate the price‑to‑earnings (P/E) ratio.

        Expects JSON with either:
          price_per_share (float) and earnings_per_share (float)
        or
          market_capitalization (float) and total_net_earnings (float)

        Returns a dict with 'pe_ratio'. If both forms are provided, the price per
        share / EPS calculation takes precedence.
        """
        price_per_share = data.get('price_per_share')
        earnings_per_share = data.get('earnings_per_share')
        market_capitalization = data.get('market_capitalization')
        total_net_earnings = data.get('total_net_earnings')
        try:
            if price_per_share is not None and earnings_per_share is not None:
                p = float(price_per_share)
                e = float(earnings_per_share)
                if e == 0:
                    return {'error': 'Earnings per share must be non‑zero'}
                return {'pe_ratio': p / e}
            elif market_capitalization is not None and total_net_earnings is not None:
                mc = float(market_capitalization)
                tn = float(total_net_earnings)
                if tn == 0:
                    return {'error': 'Total net earnings must be non‑zero'}
                return {'pe_ratio': mc / tn}
            else:
                return {'error': 'Insufficient data for P/E ratio calculation'}
        except (TypeError, ValueError):
            return {'error': 'Invalid numeric values'}


def run_server():
    """Run the HTTP server until interrupted."""
    server_address = ('0.0.0.0', PORT)
    with HTTPServer(server_address, FinancialCalculatorHandler) as httpd:
        print(f"Serving HTTP on {server_address[0]} port {server_address[1]} (http://{server_address[0]}:{server_address[1]}/) …")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped by user")


if __name__ == '__main__':
    run_server()