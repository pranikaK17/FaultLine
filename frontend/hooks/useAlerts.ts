"use client";

import { useQuery } from "@tanstack/react-query";
import { getAlerts } from "@/lib/api";
import { AlertFilters } from "@/types";

export function useAlerts(filters?: AlertFilters) {
  return useQuery({
    queryKey: ["alerts", filters],
    queryFn: () => getAlerts(filters),
    refetchInterval: 10000,
  });
}
