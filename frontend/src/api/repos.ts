import { apiFetch } from '@/api/client';
import type {
	BulkExecuteRequest,
	BulkExecuteResponse,
	BulkPreviewRequest,
	BulkPreviewResponse,
	RepoFilters,
	RepoListResponse,
	RepoSummary,
} from '@/types/repo';

export async function listRepos(filters: RepoFilters): Promise<RepoListResponse> {
	const queryParams: Record<string, string> = {};
	
	if (filters.name) {
		queryParams.name = filters.name;
	}
	if (filters.template) {
		queryParams.template = filters.template;
	}
	if (filters.language) {
		queryParams.language = filters.language;
	}
	if (filters.topic) {
		queryParams.topic = filters.topic;
	}
	if (filters.createdFrom) {
		queryParams.created_from = filters.createdFrom;
	}
	if (filters.createdTo) {
		queryParams.created_to = filters.createdTo;
	}
	
	return apiFetch<RepoListResponse>('/repos', undefined, queryParams);
}

export async function getRepo(repoName: string): Promise<RepoSummary> {
	return apiFetch<RepoSummary>(`/repos/${encodeURIComponent(repoName)}`);
}

export async function previewBulkAction(
	payload: BulkPreviewRequest,
): Promise<BulkPreviewResponse> {
	return apiFetch<BulkPreviewResponse>('/repos/bulk/preview', {
		method: 'POST',
		body: JSON.stringify(payload),
	});
}

export async function executeBulkAction(
	payload: BulkExecuteRequest,
): Promise<BulkExecuteResponse> {
	return apiFetch<BulkExecuteResponse>('/repos/bulk/execute', {
		method: 'POST',
		body: JSON.stringify(payload),
	});
}
