import { apiFetch } from '@/api/client';
import type { CollaboratorAssignRequest, CollaboratorAssignResponse } from '@/types/job';

export async function assignCollaborators(
	repoName: string,
	payload: CollaboratorAssignRequest,
): Promise<CollaboratorAssignResponse> {
	return apiFetch<CollaboratorAssignResponse>(`/repos/${encodeURIComponent(repoName)}/collaborators`, {
		method: 'POST',
		body: JSON.stringify(payload),
	});
}
