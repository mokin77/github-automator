import { useState, useEffect } from 'react';

import { ApiError } from '@/api/client';
import { getJob, retryJob } from '@/api/jobs';
import { usePollingJob } from '@/hooks/useJobs';
import { CollapsiblePanel } from '@/components/common/CollapsiblePanel';
import type { JobDetailResponse, CollaboratorAssignment, CreatedRepo, FailedRepo } from '@/types/job';

interface JobDetailPageProps {
	jobId: number;
}

export function JobDetailPage({ jobId }: JobDetailPageProps) {
	const jobQuery = usePollingJob(jobId, 2000);
	const [error, setError] = useState<string | null>(null);
	const [isRetrying, setIsRetrying] = useState(false);
	
	// Refetch on jobId change
	useEffect(() => {
		if (jobId > 0) {
			jobQuery.refetch();
		}
	}, [jobId, jobQuery]);
	
	async function handleRetry() {
		if (!jobQuery.data) return;
		
		setError(null);
		setIsRetrying(true);
		
		try {
			const response = await retryJob(jobId);
			if (response.success) {
				// Refetch the job after retry
				jobQuery.refetch();
			}
		} catch (caughtError) {
			const apiError = caughtError as ApiError;
			setError(apiError.message);
		} finally {
			setIsRetrying(false);
		}
	}
	
	function formatTimestamp(ts: string | undefined): string {
		if (!ts) return 'N/A';
		const date = new Date(ts);
		return date.toLocaleString();
	}
	
	function getStatusClass(status: string): string {
		switch (status) {
			case 'completed':
				return 'status-completed';
			case 'failed':
				return 'status-failed';
			case 'processing':
				return 'status-processing';
			case 'pending':
				return 'status-pending';
			case 'pending_retry':
				return 'status-pending-retry';
			default:
				return '';
		}
	}
	
	function renderRepoStatus(repo: CreatedRepo | FailedRepo) {
		const isSuccess = !('error' in repo);
		if (isSuccess) {
			return (
				<div className="repo-result success">
					<span className="repo-name">{repo.name}</span>
					{repo.url ? (
						<a href={repo.url} target="_blank" rel="noopener noreferrer" className="repo-url">
							View on GitHub
						</a>
					) : null}
					<span className="status-badge success">{repo.status}</span>
				</div>
			);
		}
		return (
			<div className="repo-result failed">
				<span className="repo-name">{repo.name}</span>
				<span className="status-badge failed">Failed</span>
				<p className="error-message">{repo.error}</p>
			</div>
		);
	}
	
	function renderCollaboratorAssignment(assignment: CollaboratorAssignment) {
		return (
			<div className={`collaborator-result ${assignment.status}`}>
				<span className="collaborator-info">
					<strong>{assignment.username}</strong> ({assignment.permission}) on {assignment.repo_name}
				</span>
				<span className={`status-badge ${assignment.status}`}>
					{assignment.status}
				</span>
				{assignment.error_message ? (
					<p className="error-message">{assignment.error_message}</p>
				) : null}
			</div>
		);
	}
	
	const job = jobQuery.data;
	
	// Show loading state
	if (jobQuery.isLoading && !job) {
		return (
			<div className="stack">
				<div className="page-header">
					<h1>Job #{jobId}</h1>
					<p>Loading job details...</p>
				</div>
				<div className="panel">
					<p>Fetching job information...</p>
				</div>
			</div>
		);
	}
	
	// Show error state
	if (jobQuery.error || !job) {
		return (
			<div className="stack">
				<div className="page-header">
					<h1>Job #{jobId}</h1>
				</div>
				<section className="panel panel-error">
					{(jobQuery.error as Error)?.message || 'Job not found'}
				</section>
			</div>
		);
	}
	
	const canRetry = job.status === 'failed' || job.status === 'pending_retry';
	const isAdmin = true; // TODO: Check user role for admin-only retry
	
	return (
		<div className="stack">
			<div className="page-header">
				<h1>Job #{job.id}</h1>
				<p>
					Status: <span className={`status-badge ${getStatusClass(job.status)}`}>{job.status}</span>
				</p>
			</div>
			
			{error ? (
				<section className="panel panel-error">
					{error}
				</section>
			) : null}
			
			{/* Job Summary */}
			<CollapsiblePanel title="Job Summary" defaultOpen>
				<div className="job-summary-grid">
					<div className="summary-item">
						<label>Created</label>
						<span>{formatTimestamp(job.created_at)}</span>
					</div>
					<div className="summary-item">
						<label>Started</label>
						<span>{formatTimestamp(job.started_at)}</span>
					</div>
					<div className="summary-item">
						<label>Completed</label>
						<span>{formatTimestamp(job.completed_at)}</span>
					</div>
					<div className="summary-item">
						<label>Duration</label>
						<span>
							{job.started_at && job.completed_at ? (
								new Date(job.completed_at).getTime() - new Date(job.started_at).getTime()
							) / 1000 + 's'
							 : 'N/A'}
						</span>
					</div>
					<div className="summary-item">
						<label>Retry Count</label>
						<span>{job.retry_count}</span>
					</div>
					<div className="summary-item">
						<label>Webhook URL</label>
						<span>{job.webhook_url || 'None'}</span>
					</div>
				</div>
				
				{job.error_message ? (
					<div className="error-section">
						<h3>Error</h3>
						<p className="error-message">{job.error_message}</p>
					</div>
				) : null}
				
				{canRetry && isAdmin ? (
					<div className="retry-section">
						<button 
							type="button" 
							disabled={isRetrying}
							onClick={handleRetry}
						>
							{isRetrying ? 'Retrying...' : 'Retry Job'}
						</button>
					</div>
				) : null}
			</CollapsiblePanel>
			
			{/* Repository Creation Results */}
			<CollapsiblePanel 
				title={`Repository Results (${job.created_repos.length + job.failed_repos.length})`} 
				defaultOpen
			>
				<h3>
					Successfully Created: {job.created_repos.length}
					{' | '}
					Failed: {job.failed_repos.length}
				</h3>
				
				<h4>Created Repositories</h4>
				{job.created_repos.length > 0 ? (
					<div className="repo-results">
						{job.created_repos.map((repo, index) => (
							<div key={`created-${index}`}>
								{renderRepoStatus(repo)}
							</div>
						))}
					</div>
				) : (
					<p>No repositories created yet.</p>
				)}
				
				<h4>Failed Repositories</h4>
				{job.failed_repos.length > 0 ? (
					<div className="repo-results">
						{job.failed_repos.map((repo, index) => (
							<div key={`failed-${index}`}>
								{renderRepoStatus(repo)}
							</div>
						))}
					</div>
				) : (
					<p>No failures.</p>
				)}
			</CollapsiblePanel>
			
			{/* Collaborator Assignment Results */}
			<CollapsiblePanel 
				title={`Collaborator Assignments (${job.collaborator_assignments.length})`}
			>
				<h3>
					Success: {job.collaborator_assignments.filter(a => a.status === 'success').length}
					{' | '}
					Failed: {job.collaborator_assignments.filter(a => a.status === 'failed').length}
					{' | '}
					Skipped: {job.collaborator_assignments.filter(a => a.status === 'pending').length}
				</h3>
				
				<div className="collaborator-results">
					{job.collaborator_assignments.length > 0 ? (
						job.collaborator_assignments.map((assignment, index) => (
							<div key={`collab-${index}`}>
								{renderCollaboratorAssignment(assignment)}
							</div>
						))
					) : (
						<p>No collaborator assignments yet.</p>
					)}
				</div>
			</CollapsiblePanel>
			
			{/* Original Input */}
			<CollapsiblePanel title="Original Input Configuration">
				<h3>Repositories</h3>
				<div className="input-config">
					{job.repos.map((repoConfig, index) => (
						<div key={`input-${index}`} className="repo-config">
							<div>
								<strong>{repoConfig.repo_name}</strong>
								<span>Private: {repoConfig.private ? 'Yes' : 'No'}</span>
								<span>Template: {repoConfig.template || 'None'}</span>
							</div>
							{repoConfig.collaborators.length > 0 ? (
								<div className="config-collaborators">
									Collaborators: {repoConfig.collaborators.map(c => `${c.username} (${c.permission})`).join(', ')}
								</div>
							) : null}
						</div>
					))}
				</div>
			</CollapsiblePanel>
			
			{/* Auto-refresh info for processing jobs */}
			{job.status === 'pending' || job.status === 'processing' ? (
				<div className="panel panel-info">
					<p>
						This page will automatically refresh every 2 seconds while the job is processing.
						Once completed, the refresh will stop.
					</p>
				</div>
			) : null}
		</div>
	);
}
