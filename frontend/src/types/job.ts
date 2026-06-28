export type JobStatus = 'pending' | 'processing' | 'completed' | 'failed' | 'pending_retry';

export interface CollaboratorConfig {
	username: string;
	permission: 'read' | 'write' | 'maintain' | 'admin' | 'triage';
}

export interface RepoConfig {
	repo_name: string;
	template: string | null;
	private: boolean;
	collaborators: CollaboratorConfig[];
}

export interface JobCreateRequest {
	repos: RepoConfig[];
	webhook_url?: string;
}

export interface JobCreateResponse {
	job_id: number;
	status: 'pending';
	message: string;
}

export interface JobSummary {
	id: number;
	user_id: number;
	status: JobStatus;
	repo_count: number;
	collaborator_count: number;
	created_at: string;
	completed_at?: string;
}

export interface JobListParams {
	status?: JobStatus;
	user_id?: number;
	limit?: number;
	offset?: number;
}

export interface JobListResponse {
	total: number;
	items: JobSummary[];
}

export interface CreatedRepo {
	name: string;
	url: string;
	status: string;
}

export interface FailedRepo {
	name: string;
	error: string;
}

export interface CollaboratorAssignment {
	repo_name: string;
	username: string;
	permission: string;
	status: 'pending' | 'success' | 'failed';
	error_message?: string;
}

export interface JobDetailResponse {
	id: number;
	user_id: number;
	status: JobStatus;
	webhook_url?: string;
	// Input
	repos: RepoConfig[];
	// Results
	created_repos: CreatedRepo[];
	failed_repos: FailedRepo[];
	collaborator_assignments: CollaboratorAssignment[];
	// Timestamps
	created_at: string;
	started_at?: string;
	completed_at?: string;
	error_message?: string;
	retry_count: number;
}

export interface WebhookPayload {
	event: 'job.completed' | 'job.failed';
	job_id: number;
	status: string;
	timestamp: string;
	summary: {
		repos_created: number;
		repos_failed: number;
		collaborators_assigned: number;
		collaborators_failed: number;
	};
}

export interface JobRetryResponse {
	success: boolean;
	message: string;
	job_id: number;
}

export interface CollaboratorAssignRequest {
	collaborators: CollaboratorConfig[];
}

export interface CollaboratorResult {
	username: string;
	permission: string;
	status: 'success' | 'failed' | 'skipped';
	error_message?: string;
}

export interface CollaboratorAssignResponse {
	repo_name: string;
	assigned: CollaboratorResult[];
	failed?: CollaboratorResult[];
}
