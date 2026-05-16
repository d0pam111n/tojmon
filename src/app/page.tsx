"use client";

import { useEffect, useState } from "react";
import TajikConverter from "@/components/TajikConverter";

export default function Home() {
  const [mounted, setMounted] = useState(false);
  useEffect(() => { setMounted(true); }, []);
  if (!mounted) return null;
  return <TajikConverter />;
}