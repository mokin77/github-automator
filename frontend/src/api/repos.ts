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
	return apiFetch<RepoListResponse>('/repos', undefined, {
		name: filters.name,
		template: filters.template,
		language: filters.language,
		topic: filters.topic,
		created_from: filters.createdFrom,
		created_to: filters.createdTo,
	});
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
