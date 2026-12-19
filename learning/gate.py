from learning.restrict import launch

if __name__=='__main__':
    for role in ('train','validation','infer'):
        launch(role,'probe')
    for role in ('train','validation'):
        launch(role,'stats')
