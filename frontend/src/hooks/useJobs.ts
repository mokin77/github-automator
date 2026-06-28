import { useQuery, useQueryClient } from '@tanstack/react-query';

import { getJob, listJobs } from '@/api/jobs';
import type { JobListParams, JobDetailResponse, JobListResponse } from '@/types/job';

export function useJobs(params?: JobListParams) {
	return useQuery<JobListResponse>({
		queryKey: ['jobs', params],
		queryFn: () => listJobs(params),
		staleTime: 15_000,
	});
}

export function useJob(jobId: number) {
	return useQuery<JobDetailResponse>({
		queryKey: ['job', jobId],
		queryFn: () => getJob(jobId),
		staleTime: 5_000,
		enabled: jobId > 0,
	});
}

export function usePollingJob(jobId: number, interval: number = 2000) {
	const queryClient = useQueryClient();
	
	const query = useQuery<JobDetailResponse>({
		queryKey: ['job', jobId],
		queryFn: () => getJob(jobId),
		enabled: jobId > 0,
		refetchInterval: interval,
		refetchIntervalInBackground: true,
	});
	
	// Stop polling when job is completed or failed
	if (query.data && (query.data.status === 'completed' || query.data.status === 'failed')) {
		queryClient.setQueryDefaults(['job', jobId], {
			refetchInterval: undefined,
		});
	}
	
	return query;
}
