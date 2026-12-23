"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import type { Currency } from "@/types";

interface CurrencyCtx {
  currency: Currency;
  setCurrency: (c: Currency) => void;
  formatAmount: (amount: number, cur?: Currency) => string;
}

const CurrencyContext = createContext<CurrencyCtx>({
  currency: "INR",
  setCurrency: () => {},
  formatAmount: (amount, cur = "INR") =>
    cur === "USD" ? `$${amount.toLocaleString("en-US")}` : `₹${amount.toLocaleString("en-IN")}`,
});

export function CurrencyProvider({ children }: { children: React.ReactNode }) {
  const [currency, setCurrencyState] = useState<Currency>("INR");

  useEffect(() => {
    const saved = localStorage.getItem("aivoryx_currency") as Currency | null;
    if (saved === "INR" || saved === "USD") {
      setCurrencyState(saved);
    }
  }, []);

  const setCurrency = (c: Currency) => {
    setCurrencyState(c);
    localStorage.setItem("aivoryx_currency", c);
  };

  const formatAmount = (amount: number, cur: Currency = currency) =>
    cur === "USD"
      ? `$${Math.round(amount).toLocaleString("en-US")}`
      : `₹${Math.round(amount).toLocaleString("en-IN")}`;

  return (
    <CurrencyContext.Provider value={{ currency, setCurrency, formatAmount }}>
      {children}
    </CurrencyContext.Provider>
  );
}

export const useCurrency = () => useContext(CurrencyContext);
