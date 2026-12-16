# Send-to-peer cover note (copy/paste)

Hi [name],

I'm sending BTC Cryptography Agility as an open experimental
framework for post-quantum Bitcoin migration and recovery research
(not a new cryptocurrency, not a production upgrade). This edition
includes the latest R2/R3/F1 + R4 adversarial rounds.

Please start with POSITIONING.md, CATCHUP_R2_R4.md, then
review/REVIEW_REQUEST_FRAMEWORK_V04.md. Code/model:
https://github.com/kvandre12-commits/model-board/tree/main/btc-cryptography

Quick reproduce:

  tar xzf BTC-Agility-Framework-Peer-Review-v04-R2.tgz
  cd BTC-Agility-Framework-Peer-Review-v04-R2
  sha256sum -c SHA256SUMS.txt
  tar xzf assets/btc-agility-v04-bundle.tgz
  cd bundle && sha256sum -c MANIFEST.sha256 && ./REPRODUCE.sh

Expected: 28/28 OK; 33/0 + 7/0 deterministic; ALL CHECKS PASSED.

Please return severity-ordered findings (file/line + reproduction)
and PASS / PASS WITH CONDITIONS / FAIL for the toy scope, plus what
you ran/did not review. Negative results welcome — preserved here.

Thanks,
Kurtis Van Dress, SharpEdge lab
