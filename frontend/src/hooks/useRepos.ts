import { useQuery } from '@tanstack/react-query';

import { getRepo, listRepos } from '@/api/repos';
import type { RepoFilters } from '@/types/repo';

export function useRepos(filters: RepoFilters) {
	return useQuery({
		queryKey: ['repos', filters],
		queryFn: () => listRepos(filters),
		staleTime: 30_000,
	});
}

export function useRepo(repoName: string) {
	return useQuery({
		queryKey: ['repo', repoName],
		queryFn: () => getRepo(repoName),
		staleTime: 60_000,
		enabled: repoName.length > 0,
	});
}
