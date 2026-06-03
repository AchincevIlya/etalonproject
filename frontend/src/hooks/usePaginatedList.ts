/**
 * Универсальный хук для постраничной загрузки данных из API.
 *
 * Стабилизирован, чтобы не вызывать бесконечный цикл:
 * - параметры передаются как объект, но сравниваются через JSON-сериализацию
 * - fetcher хранится в useRef, чтобы не пересоздавать reload при каждом рендере
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import type { Paginated } from '../types';
import { extractError } from '../api/client';

type Params = Record<string, string | number | boolean | null | undefined>;
type ListFn<T> = (params: Params) => Promise<Paginated<T>>;

interface UsePaginatedListOptions {
  pageSize?: number;
}

export function usePaginatedList<T>(
  fetcher: ListFn<T>,
  baseParams: Params = {},
  options: UsePaginatedListOptions = {},
) {
  const [items, setItems] = useState<T[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pageSize = options.pageSize ?? 50;

  // Храним fetcher в ref, чтобы он не вызывал пересоздание reload
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  // Сериализуем baseParams в стабильный ключ
  const paramsKey = JSON.stringify(baseParams);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Десериализуем актуальные параметры из ключа
      const currentParams = JSON.parse(paramsKey) as Params;
      const resp = await fetcherRef.current({ ...currentParams, page, page_size: pageSize });
      setItems(resp.items);
      setTotal(resp.total);
    } catch (err) {
      setError(extractError(err));
      setItems([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, [paramsKey, page, pageSize]);

  useEffect(() => {
    reload();
  }, [reload]);

  // Сброс страницы на 1 при изменении параметров (поиск, фильтр)
  useEffect(() => {
    setPage(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paramsKey]);

  return {
    items, total, page, pageSize, loading, error,
    setPage, reload,
  };
}
