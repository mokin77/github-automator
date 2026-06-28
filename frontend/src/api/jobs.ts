import { apiFetch } from '@/api/client';
import type {
	JobCreateRequest,
	JobCreateResponse,
	JobDetailResponse,
	JobListParams,
	JobListResponse,
	JobRetryResponse,
} from '@/types/job';

export async function createJob(payload: JobCreateRequest): Promise<JobCreateResponse> {
	return apiFetch<JobCreateResponse>('/jobs/repos', {
		method: 'POST',
		body: JSON.stringify(payload),
	});
}

export async function getJob(jobId: number): Promise<JobDetailResponse> {
	return apiFetch<JobDetailResponse>(`/jobs/${jobId}`);
}

export async function listJobs(params?: JobListParams): Promise<JobListResponse> {
	const queryParams: Record<string, string> = {};
	
	if (params?.status) {
		queryParams.status = params.status;
	}
	if (params?.user_id !== undefined) {
		queryParams.user_id = params.user_id.toString();
	}
	if (params?.limit !== undefined) {
		queryParams.limit = params.limit.toString();
	}
	if (params?.offset !== undefined) {
		queryParams.offset = params.offset.toString();
	}
	
	return apiFetch<JobListResponse>('/jobs', undefined, queryParams);
}

export async function retryJob(jobId: number): Promise<JobRetryResponse> {
	return apiFetch<JobRetryResponse>(`/jobs/${jobId}/retry`, {
		method: 'POST',
	});
}
