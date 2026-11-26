from __future__ import annotations

from enum import StrEnum

class FRED_Observation(StrEnum):
    ### Inflation
    # Seasonality Adjusted Consumer Price Index, measuring changes in consumer prices.
    cpi = "CPIAUCSL"
    # CPI excluding food and energy.
    core_cpi = "CPILFESL"
    # value of goods and services purchased by, or on behalf of, U.S.
    pce = "PCEPI"
    # Producer Price Index, measuring prices received by domestic producers.
    ppi = "PPIACO"

    ### Employment
    # Percentage of the labor force unemployed.
    unemployment = "UNRATE"
    # Total nonfarm employees in the US.
    payrolls = "PAYEMS"

    # Weekly applications for unemployment insurance.
    initial_claims =  "ICSA"

    ### Economic growth
    # Real Gross Domestic Product.
    gdp = "GDPC1"
    # Output of manufacturing, mining, and utilities.
    industrial_production = "INDPRO"
    # Total sales at US retail businesses.
    retail_sales = "RSAFS"

    ### Monetary policy
    # Effective overnight interbank lending rate.
    # Measures the prevailing short-term interest rate environment.
    fed_funds = "FEDFUNDS"
    # Yield on 2-year US Treasury securities.
    treasury_2y = "DGS2"
    # Yield on 10-year US Treasury securities.
    treasury_10y = "DGS10"

    ### Credit
    # Yield spread between below-investment-grade corporate bonds and comparable Treasuries.
    # Measures perceived corporate credit risk and risk appetite.
    # high_yield_spread = "BAMLH0A0HYM2"
    # Broad measure of US financial conditions.
    # Captures stress across money markets, debt markets, and equity markets.
    financial_conditions = "NFCI"

    ### Money supply
    # Narrow money supply, including currency and liquid deposits.
    # Provides insight into immediately available monetary liquidity.
    m1 = "M1SL"
    # Broader money supply, including M1 and certain savings deposits and other liquid assets.
    # Provides a broader measure of monetary liquidity.
    m2 = "M2SL"