import { useMemo, useState } from 'react';

import type { RepoSummary } from '@/types/repo';
import { useRepoSelectionStore } from '@/store/repoSelectionStore';

interface RepoTableProps {
	repos: RepoSummary[];
	isLoading: boolean;
}

type SortKey = 'name' | 'private' | 'archived' | 'language' | 'template' | 'topics' | 'created_at' | 'pushed_at';
type SortDirection = 'asc' | 'desc';
type ArchivedFilter = 'all' | 'active' | 'archived';
type VisibilityFilter = 'all' | 'public' | 'private';

export function RepoTable({ repos, isLoading }: RepoTableProps) {
	const selectedRepoNames = useRepoSelectionStore((state) => state.selectedRepoNames);
	const toggleSelection = useRepoSelectionStore((state) => state.toggleSelection);
	const setAll = useRepoSelectionStore((state) => state.setAll);
	const [sortKey, setSortKey] = useState<SortKey>('name');
	const [sortDirection, setSortDirection] = useState<SortDirection>('asc');
	const [visibilityFilter, setVisibilityFilter] = useState<VisibilityFilter>('all');
	const [archivedFilter, setArchivedFilter] = useState<ArchivedFilter>('all');
	const [languageFilter, setLanguageFilter] = useState('all');
	const [templateFilter, setTemplateFilter] = useState('all');
	const [topicFilter, setTopicFilter] = useState('all');
	const languageOptions = useMemo(
		() =>
			[...new Set(repos.map((repo) => repo.language).filter((value): value is string => Boolean(value)))].sort(
				(left, right) => left.localeCompare(right),
			),
		[repos],
	);
	const templateOptions = useMemo(
		() =>
			[...new Set(repos.map((repo) => repo.template).filter((value): value is string => Boolean(value)))].sort(
				(left, right) => left.localeCompare(right),
			),
		[repos],
	);
	const topicOptions = useMemo(
		() =>
			[...new Set(repos.flatMap((repo) => repo.topics))].sort((left, right) => left.localeCompare(right)),
		[repos],
	);

	const visibleRepos = useMemo(() => {
		const filteredRepos = repos.filter((repo) => {
			if (visibilityFilter !== 'all' && (repo.private ? 'private' : 'public') !== visibilityFilter) {
				return false;
			}

			if (archivedFilter === 'active') {
				if (repo.archived) {
					return false;
				}
			}
			if (archivedFilter === 'archived' && !repo.archived) {
				return false;
			}

			if (languageFilter !== 'all' && (repo.language ?? '') !== languageFilter) {
				return false;
			}

			if (templateFilter !== 'all' && (repo.template ?? '') !== templateFilter) {
				return false;
			}

			if (topicFilter !== 'all' && !repo.topics.includes(topicFilter)) {
				return false;
			}

			if (archivedFilter === 'archived') {
				return repo.archived;
			}
			return true;
		});

		const directionMultiplier = sortDirection === 'asc' ? 1 : -1;

		return [...filteredRepos].sort((left, right) => {
			let comparison = 0;

			if (sortKey === 'name') {
				comparison = left.name.localeCompare(right.name);
			} else if (sortKey === 'private') {
				comparison = Number(left.private) - Number(right.private);
			} else if (sortKey === 'archived') {
				comparison = Number(left.archived) - Number(right.archived);
			} else if (sortKey === 'language') {
				comparison = (left.language ?? '').localeCompare(right.language ?? '');
			} else if (sortKey === 'template') {
				comparison = (left.template ?? '').localeCompare(right.template ?? '');
			} else if (sortKey === 'topics') {
				comparison = left.topics.join(', ').localeCompare(right.topics.join(', '));
			} else if (sortKey === 'created_at') {
				comparison = left.created_at.localeCompare(right.created_at);
			} else if (sortKey === 'pushed_at') {
				comparison = (left.pushed_at ?? '').localeCompare(right.pushed_at ?? '');
			}

			return comparison * directionMultiplier || left.name.localeCompare(right.name);
		});
	}, [
		archivedFilter,
		languageFilter,
		repos,
		sortDirection,
		sortKey,
		templateFilter,
		topicFilter,
		visibilityFilter,
	]);

	function toggleSort(nextKey: SortKey) {
		if (sortKey === nextKey) {
			setSortDirection((currentValue) => (currentValue === 'asc' ? 'desc' : 'asc'));
			return;
		}

		setSortKey(nextKey);
		setSortDirection('asc');
	}

	function renderSortButton(label: string, key: SortKey) {
		const isActive = sortKey === key;
		const symbol = isActive ? (sortDirection === 'asc' ? 'A-Z' : 'Z-A') : '↕';

		return (
			<div className="repo-table-header-title">
				<span>{label}</span>
				<button type="button" className="repo-table-sort-button" onClick={() => toggleSort(key)}>
					{symbol}
				</button>
			</div>
		);
	}

	function renderHeaderSelect<T extends string>({
		value,
		options,
		onChange,
	}: {
		value: T | 'all';
		options: T[];
		onChange: (nextValue: T | 'all') => void;
	}) {
		return (
			<div className="repo-table-header-control">
				<select value={value} onChange={(event) => onChange(event.target.value as T | 'all')}>
					<option value="all">All</option>
					{options.map((option) => (
						<option key={option} value={option}>
							{option}
						</option>
					))}
				</select>
			</div>
		);
	}

	const allSelected =
		visibleRepos.length > 0 && visibleRepos.every((repo) => selectedRepoNames.includes(repo.name));

	return (
		<section className="panel">
			<h2>Repositories</h2>
			{isLoading ? <p>Loading repositories...</p> : null}
			{!isLoading && visibleRepos.length === 0 ? <p>No repositories match current filters.</p> : null}
			{!isLoading && visibleRepos.length > 0 ? (
				<table className="repo-table">
					<thead>
						<tr>
							<th>
								<input
									type="checkbox"
									checked={allSelected}
									onChange={(event) =>
										setAll(event.target.checked ? visibleRepos.map((repo) => repo.name) : [])
									}
								/>
							</th>
							<th>
								{renderSortButton('Name', 'name')}
							</th>
							<th>
								{renderSortButton('Visibility', 'private')}
								{renderHeaderSelect({
									value: visibilityFilter,
									options: ['public', 'private'],
									onChange: setVisibilityFilter,
								})}
							</th>
							<th>
								{renderSortButton('Archived', 'archived')}
								{renderHeaderSelect({
									value: archivedFilter,
									options: ['active', 'archived'],
									onChange: setArchivedFilter,
								})}
							</th>
							<th>
								{renderSortButton('Language', 'language')}
								{renderHeaderSelect({
									value: languageFilter,
									options: languageOptions,
									onChange: setLanguageFilter,
								})}
							</th>
							<th>
								{renderSortButton('Template', 'template')}
								{renderHeaderSelect({
									value: templateFilter,
									options: templateOptions,
									onChange: setTemplateFilter,
								})}
							</th>
							<th>
								{renderSortButton('Topics', 'topics')}
								{renderHeaderSelect({
									value: topicFilter,
									options: topicOptions,
									onChange: setTopicFilter,
								})}
							</th>
						</tr>
					</thead>
					<tbody>
						{visibleRepos.map((repo) => (
							<tr key={repo.name}>
								<td>
									<input
										type="checkbox"
										checked={selectedRepoNames.includes(repo.name)}
										onChange={() => toggleSelection(repo.name)}
									/>
								</td>
								<td>{repo.name}</td>
								<td>{repo.private ? 'Private' : 'Public'}</td>
								<td>{repo.archived ? 'Yes' : 'No'}</td>
								<td>{repo.language ?? '-'}</td>
								<td>{repo.template ?? '-'}</td>
								<td>{repo.topics.join(', ') || '-'}</td>
							</tr>
						))}
					</tbody>
				</table>
			) : null}
		</section>
	);
}
