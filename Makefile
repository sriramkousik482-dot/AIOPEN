run:
	python src/clean.py
	python src/answers.py
	python src/margin.py
	python src/experiment.py
	python src/scenarios.py
	python src/bonus.py
	python src/build_report.py
app:
	streamlit run app/streamlit_app.py
