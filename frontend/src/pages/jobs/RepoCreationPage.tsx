import { useState, useMemo, useEffect } from 'react';

import { ApiError } from '@/api/client';
import { listRepos } from '@/api/repos';
import { createJob } from '@/api/jobs';
import { CollapsiblePanel } from '@/components/common/CollapsiblePanel';
import type { JobCreateRequest, RepoConfig, CollaboratorConfig } from '@/types/job';
import type { RepoSummary } from '@/types/repo';

export function RepoCreationPage() {
	
	// Form state
	const [courseCode, setCourseCode] = useState('');
	const [schoolYear, setSchoolYear] = useState('');
	const [groupCount, setGroupCount] = useState(0);
	const [template, setTemplate] = useState<string>('');
	const [isPrivate, setIsPrivate] = useState(true);
	const [permission, setPermission] = useState<'write' | 'maintain'>('write');
	const [csvCollaborators, setCsvCollaborators] = useState('');
	const [webhookUrl, setWebhookUrl] = useState('');
	
	// Generated repo names
	const [repoNames, setRepoNames] = useState<string[]>([]);
	
	// Templates from org
	const [templates, setTemplates] = useState<string[]>([]);
	const [isLoadingTemplates, setIsLoadingTemplates] = useState(false);
	
	// UI state
	const [error, setError] = useState<string | null>(null);
	const [isCreating, setIsCreating] = useState(false);
	const [parseError, setParseError] = useState<string | null>(null);
	
	// Fetch templates from org
	useEffect(() => {
		async function fetchTemplates() {
			if (isLoadingTemplates) return;
			setIsLoadingTemplates(true);
			try {
				const response = await listRepos({});
				// Extract unique template names from repos that have templates
				const uniqueTemplates = Array.from(
					new Set(response.items.filter(r => r.template).map(r => r.template as string))
				);
				setTemplates(uniqueTemplates);
			} catch {
				// If we can't fetch templates, continue without them
				setTemplates([]);
			} finally {
				setIsLoadingTemplates(false);
			}
		}
		fetchTemplates();
	}, [isLoadingTemplates]);
	
	// Auto-generate repo names when inputs change
	useEffect(() => {
		if (courseCode && schoolYear && groupCount > 0) {
			const names: string[] = [];
			for (let i = 1; i <= groupCount; i++) {
				const paddedNum = i.toString().padStart(2, '0');
				names.push(`${courseCode}-${schoolYear}-G${paddedNum}`);
			}
			setRepoNames(names);
		} else {
			setRepoNames([]);
		}
	}, [courseCode, schoolYear, groupCount]);
	
	// Parse CSV collaborators
	const parsedCollaborators = useMemo<Record<string, CollaboratorConfig[]>>(() => {
		const result: Record<string, CollaboratorConfig[]> = {};
		
		if (!csvCollaborators.trim()) {
			return result;
		}
		
		const lines = csvCollaborators.split('\n').filter(line => line.trim());
		
		for (const line of lines) {
			const parts = line.split(',').map(p => p.trim());
			
			// Expected format: repo_name,username,permission
			if (parts.length < 2) {
				setParseError(`Invalid CSV line: "${line}". Expected format: repo_name,username,permission`);
				return {};
			}
			
			const repoName = parts[0];
			const username = parts[1];
			const collaboratorPermission = (parts[2] as 'write' | 'maintain') || permission;
			
			if (!result[repoName]) {
				result[repoName] = [];
			}
			
			result[repoName].push({
				username,
				permission: collaboratorPermission,
			});
		}
		
		setParseError(null);
		return result;
	}, [csvCollaborators, permission]);
	
	// Validate form
	const isFormValid = useMemo(() => {
		// At least one repo name is required
		if (repoNames.length === 0) {
			return false;
		}
		
		// If collaborators are provided, validate them
		if (csvCollaborators.trim()) {
			return Object.keys(parsedCollaborators).length > 0;
		}
		
		return true;
	}, [repoNames, csvCollaborators, parsedCollaborators]);
	
	// Build the request payload
	const requestPayload = useMemo<JobCreateRequest>(() => {
		const repos: RepoConfig[] = repoNames.map(repoName => ({
			repo_name: repoName,
			template: template || null,
			private: isPrivate,
			collaborators: parsedCollaborators[repoName] || [],
		}));
		
		return {
			repos,
			webhook_url: webhookUrl || undefined,
		};
	}, [repoNames, template, isPrivate, parsedCollaborators, webhookUrl]);
	
	async function handleCreate() {
		if (!isFormValid) {
			setError('Please fill in all required fields');
			return;
		}
		
		setError(null);
		setIsCreating(true);
		
		try {
			const response = await createJob(requestPayload);
			// Redirect to job detail page as per user's answer (B)
			window.location.hash = `#/jobs/${response.job_id}`;
		} catch (caughtError) {
			const apiError = caughtError as ApiError;
			setError(apiError.message);
		} finally {
			setIsCreating(false);
		}
	}
	
	// Calculate school year based on current date (for auto-suggestion)
	const currentSchoolYear = useMemo(() => {
		const now = new Date();
		const year = now.getFullYear();
		const start = now.getMonth() >= 7 ? year : year - 1;
		return (start % 100).toString().padStart(2, '0');
	}, []);
	
	return (
		<div className="stack">
			<div className="page-header">
				<h1>Create Repositories</h1>
				<p>Create one or multiple repositories with optional collaborator assignments</p>
			</div>
			
			{error ? (
				<section className="panel panel-error">
					{error}
				</section>
			) : null}
			
			<CollapsiblePanel 
				title="Repository Configuration" 
				defaultOpen 
				subtitle="Define the repositories to create"
			>
				<div className="filters-grid">
					<label>
						Course Code*
						<input 
							value={courseCode} 
							onChange={(e) => setCourseCode(e.target.value.toUpperCase())} 
							placeholder="e.g., SEB"
						/>
					</label>
					
					<label>
						School Year*
						<input 
							value={schoolYear} 
							onChange={(e) => setSchoolYear(e.target.value)} 
							placeholder={`e.g., ${currentSchoolYear}`}
						/>
					</label>
					
					<label>
						Number of Groups*
						<input 
							type="number" 
							value={groupCount} 
							onChange={(e) => setGroupCount(parseInt(e.target.value) || 0)} 
							min="1"
							placeholder="e.g., 5"
						/>
					</label>
					
					<label>
						Template Repository
						<select 
							value={template} 
							onChange={(e) => setTemplate(e.target.value)} 
							disabled={isLoadingTemplates}
						>
							<option value="">No template</option>
							{templates.map(t => (
								<option key={t} value={t}>{t}</option>
							))}
						</select>
					</label>
					
					<label>
						Visibility
						<select 
							value={isPrivate ? 'private' : 'public'} 
							onChange={(e) => setIsPrivate(e.target.value === 'private')}
						>
							<option value="private">Private</option>
							<option value="public">Public</option>
						</select>
					</label>
					
					<label>
						Default Permission
						<select 
							value={permission} 
							onChange={(e) => setPermission(e.target.value as 'write' | 'maintain')}
						>
							<option value="write">Write</option>
							<option value="maintain">Maintain</option>
						</select>
					</label>
				</div>
				
				{/* Generated repo names preview */}
				{repoNames.length > 0 ? (
					<div className="repo-names-preview">
						<h3>Generated Repository Names:</h3>
						<div className="repo-names-list">
							{repoNames.map((name, index) => (
								<span key={index} className="repo-name-badge">
									{name}
								</span>
							))}
						</div>
					</div>
				) : null}
			</CollapsiblePanel>
			
			<CollapsiblePanel 
				title="Collaborators" 
				subtitle="Optional: Assign collaborators to repositories via CSV"
			>
				<div className="filters-grid">
					<label>
						CSV Collaborators (Optional)
						<textarea 
							value={csvCollaborators} 
							onChange={(e) => setCsvCollaborators(e.target.value)} 
							placeholder={`Format:\nrepo_name,username,permission\n\nExample:\nSEB-26-G01,alice,write\nSEB-26-G01,bob,write\nSEB-26-G02,charlie,maintain`}
							rows={5}
						/>
					</label>
				</div>
				{parseError ? (
					<p className="parse-error">{parseError}</p>
				) : null}
				{Object.keys(parsedCollaborators).length > 0 ? (
					<div className="collaborators-preview">
						<h3>Parsed Collaborators:</h3>
						{Object.entries(parsedCollaborators).map(([repoName, collabs]) => (
							<div key={repoName} className="collaborator-group">
								<strong>{repoName}:</strong>
								{collabs.map(collab => (
									<span key={collab.username} className="collaborator-badge">
										{collab.username} ({collab.permission})
									</span>
								))}
							</div>
						))}
					</div>
				) : null}
			</CollapsiblePanel>
			
			<CollapsiblePanel 
				title="Webhook Notification" 
				subtitle="Optional: Get notified when the job completes"
			>
				<div className="filters-grid">
					<label>
						Webhook URL (Optional)
						<input 
							value={webhookUrl} 
							onChange={(e) => setWebhookUrl(e.target.value)} 
							placeholder="https://your-app.com/webhook"
						/>
					</label>
				</div>
				<p className="help-text">
					Leave empty to use default behavior. The job will be processed asynchronously.
				</p>
			</CollapsiblePanel>
			
			<div className="filters-actions">
				<button 
					type="button" 
					disabled={!isFormValid || isCreating}
					onClick={handleCreate}
				>
					{isCreating ? 'Creating repositories...' : 'Create Repositories'}
				</button>
			</div>
			
			{!isFormValid && repoNames.length === 0 ? (
				<p className="help-text warning">
					Please enter Course Code, School Year, and Number of Groups to generate repository names.
				</p>
			) : null}
		</div>
	);
}
