from github import Github
import os

class GitHubIntegrator:
    def __init__(self, token=None, repo_name=None, branch="main"):
        self.token = token
        self.repo_name = repo_name
        self.branch = branch
        self.client = Github(token) if token else None
        self.repo = self.client.get_repo(repo_name) if self.client and repo_name else None

    def commit_fix(self, fix, file_path, message="Auto-fix"):
        if not self.repo:
            return
        with open(file_path, "r") as f:
            content = f.read()
        # Find file in repo
        repo_file_path = file_path
        if os.path.isabs(repo_file_path):
            repo_root = self.repo.full_name.split('/')[-1]
            idx = repo_file_path.find(repo_root)
            if idx >= 0:
                repo_file_path = repo_file_path[idx+len(repo_root)+1:]
        try:
            file_sha = self.repo.get_contents(repo_file_path, ref=self.branch).sha
            self.repo.update_file(repo_file_path, message, content, file_sha, branch=self.branch)
        except Exception as e:
            # Maybe the file isn't present or path is wrong
            pass