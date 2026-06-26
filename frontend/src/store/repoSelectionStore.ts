import { create } from 'zustand';

interface RepoSelectionStore {
	selectedRepoNames: string[];
	toggleSelection: (repoName: string) => void;
	clearSelection: () => void;
	setAll: (repoNames: string[]) => void;
}

export const useRepoSelectionStore = create<RepoSelectionStore>((set) => ({
	selectedRepoNames: [],
	toggleSelection: (repoName) =>
		set((state) => {
			const isSelected = state.selectedRepoNames.includes(repoName);
			return {
				selectedRepoNames: isSelected
					? state.selectedRepoNames.filter((name) => name !== repoName)
					: [...state.selectedRepoNames, repoName],
			};
		}),
	clearSelection: () => set({ selectedRepoNames: [] }),
	setAll: (repoNames) => set({ selectedRepoNames: repoNames }),
}));
