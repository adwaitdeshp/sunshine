"use client";

import { useEffect } from "react";
import { getConfig } from "@/lib/api";

// Cookie-free visitor counting with GoatCounter (https://www.goatcounter.com).
// Off unless the server sets SUNSHINE_GOATCOUNTER to the GoatCounter site code.
// It records page views, country, browser, operating system and screen size; never names.
export function Analytics() {
  useEffect(() => {
    getConfig()
      .then((c) => {
        if (!c.goatcounter || document.querySelector("script[data-goatcounter]")) return;
        const s = document.createElement("script");
        s.async = true;
        s.src = "https://gc.zgo.at/count.js";
        s.dataset.goatcounter = `https://${c.goatcounter}.goatcounter.com/count`;
        document.body.appendChild(s);
      })
      .catch(() => {});
  }, []);
  return null;
}
