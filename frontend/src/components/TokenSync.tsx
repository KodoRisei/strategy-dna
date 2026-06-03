"use client";

import { useEffect } from "react";
import { useSession } from "next-auth/react";
import { setAuthToken } from "@/lib/api-client";

export function TokenSync() {
  const { data: session } = useSession();
  useEffect(() => {
    const token = (session as { accessToken?: string } | null)?.accessToken ?? null;
    setAuthToken(token);
  }, [session]);
  return null;
}
