import { useQuery } from "@tanstack/react-query";
import type { EvalData, GuardCase, Question, Retrieval, RowGroup, SqlReference, StaticData } from "./types";

async function load<T>(path: string): Promise<T> {
  const response = await fetch(`/demo/${path}`);
  // Rebuilding the files (make demo-data) is in the README, not on the page.
  if (!response.ok) throw new Error(`The recorded file ${path} did not load (status ${response.status}).`);
  return (await response.json()) as T;
}

const staleNever = { staleTime: Infinity, retry: false } as const;

export const useStatic = () => useQuery({ queryKey: ["static"], queryFn: () => load<StaticData>("static.json"), ...staleNever });
export const useQuestions = () => useQuery({ queryKey: ["questions"], queryFn: () => load<Question[]>("questions.json"), ...staleNever });
export const useRetrieval = () => useQuery({ queryKey: ["retrieval"], queryFn: () => load<Retrieval>("retrieval.json"), ...staleNever });
export const useEval = () => useQuery({ queryKey: ["eval"], queryFn: () => load<EvalData>("eval.json"), ...staleNever });
export const useGuard = () => useQuery({ queryKey: ["guard"], queryFn: () => load<GuardCase[]>("raw/guard.json"), ...staleNever });
export const useSqlReference = () => useQuery({ queryKey: ["sqlref"], queryFn: () => load<SqlReference[]>("raw/sql_reference.json"), ...staleNever });
export const useChunks = (file: string) =>
  useQuery({ queryKey: ["chunks", file], queryFn: () => load<RowGroup[]>(`raw/chunks/${file.replace("/", "__")}.json`), ...staleNever });

export const RAW_BASE = "/demo/raw";
