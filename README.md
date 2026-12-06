# yubi-challenge-High-Precision-Bond-Pricing-Engine
Bond pricing engine that handles market data, complex term-sheet conventions, day-count fractions, cash-flow schedules, price elasticity of demand.

python -m src.main --sample

docker build -t yubi-bond-engine .
docker run --rm yubi-bond-engine
