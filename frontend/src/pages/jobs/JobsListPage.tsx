import { useState } from 'react';

import { useJobs } from '@/hooks/useJobs';
import { CollapsiblePanel } from '@/components/common/CollapsiblePanel';
import type { JobSummary, JobStatus } from '@/types/job';

export function JobsListPage() {
	const [statusFilter, setStatusFilter] = useState<JobStatus | ''>('');
	const [limit, setLimit] = useState(50);
	
	const jobsQuery = useJobs({
		status: statusFilter || undefined,
		limit,
		offset: 0,
	});
	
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
	
	function formatTimestamp(ts: string | undefined): string {
		if (!ts) return 'N/A';
		const date = new Date(ts);
		return date.toLocaleString();
	}
	
	function formatDuration(job: JobSummary): string {
		if (!job.completed_at) return 'Processing...';
		if (!job.created_at) return 'N/A';
		
		// Note: JobSummary doesn't have started_at, so we approximate with created_at
		const start = new Date(job.created_at).getTime();
		const end = new Date(job.completed_at).getTime();
		const seconds = Math.floor((end - start) / 1000);
		
		if (seconds < 60) return `${seconds}s`;
		const minutes = Math.floor(seconds / 60);
		const remainingSeconds = seconds % 60;
		if (minutes < 60) return `${minutes}m ${remainingSeconds}s`;
		const hours = Math.floor(minutes / 60);
		const remainingMinutes = minutes % 60;
		return `${hours}h ${remainingMinutes}m`;
	}
	
	function handleViewJob(jobId: number) {
		window.location.hash = `#/jobs/${jobId}`;
	}
	
	const statusOptions: JobStatus[] = ['pending', 'processing', 'completed', 'failed', 'pending_retry'];
	
	return (
		<div className="stack">
			<div className="page-header">
				<p>View and manage repository creation jobs</p>
			</div>
			
			{jobsQuery.error ? (
				<section className="panel panel-error">
					{(jobsQuery.error as Error).message}
				</section>
			) : null}
			
			<CollapsiblePanel title="Filters" defaultOpen subtitle="Filter jobs by status">
				<div className="filters-grid">
					<label>
						Status
						<select 
							value={statusFilter} 
							onChange={(e) => setStatusFilter(e.target.value as JobStatus | '')}
						>
							<option value="">All Statuses</option>
							{statusOptions.map(status => (
								<option key={status} value={status}>{status}</option>
							))}
						</select>
					</label>
					
					<label>
						Limit
						<select 
							value={limit} 
							onChange={(e) => setLimit(parseInt(e.target.value) || 50)}
						>
							<option value="10">10</option>
							<option value="25">25</option>
							<option value="50">50</option>
							<option value="100">100</option>
						</select>
					</label>
				</div>
			</CollapsiblePanel>
			
			{jobsQuery.isLoading ? (
				<div className="panel">
					<p>Loading jobs...</p>
				</div>
			) : (
				<div className="panel">
					<div className="table-header">
						<span>Total: {jobsQuery.data?.total ?? 0} jobs</span>
						<a href="#/jobs/create" className="button-primary">
							Create New Job
						</a>
					</div>
					
					{jobsQuery.data?.items.length === 0 ? (
						<p className="no-results">No jobs found.</p>
					) : (
						<div className="job-list">
							{jobsQuery.data?.items.map((job: JobSummary) => (
								<div 
									key={job.id} 
									className="job-item" 
									onClick={() => handleViewJob(job.id)}
								>
									<div className="job-id">#{job.id}</div>
									<div className="job-status">
										<span className={`status-badge ${getStatusClass(job.status)}`}>
											{job.status}
										</span>
									</div>
									<div className="job-repos">
										{job.repo_count} repos, {job.collaborator_count} collaborators
									</div>
									<div className="job-created">{formatTimestamp(job.created_at)}</div>
									<div className="job-duration">{formatDuration(job)}</div>
								</div>
							))}
						</div>
					)}
				</div>
			)}
		</div>
	);
}
