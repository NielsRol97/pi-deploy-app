param(
    [Parameter(Mandatory = $true)][string]$ProjectName,
    [Parameter(Mandatory = $true)][string]$LocalPath
)

python .\deploy_to_pi_auto.py `
  --project-name $ProjectName `
  --local-path $LocalPath
